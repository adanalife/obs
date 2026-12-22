{
  description = "The OBS streaming container, built from nixpkgs with no base distro";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
  # OBS and the graphics stack it loads, which the stable branch holds a major
  # behind. Everything else stays on nixpkgs.
  inputs.nixpkgs-unstable.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    {
      self,
      nixpkgs,
      nixpkgs-unstable,
    }:
    let
      inherit (nixpkgs) lib;
      image =
        system:
        let
          pkgs = import nixpkgs {
            inherit system;
            # Trebuchet MS, which the onscreen text sources name.
            config.allowUnfreePredicate = p: lib.getName p == "corefonts";
          };
          # OBS, Mesa and the Intel media driver come from one package set:
          # Mesa's loaders (libgbm, libEGL, in OBS's closure) refuse drivers
          # from a different Mesa build, so mixing sets breaks the VAAPI path.
          gfx = import nixpkgs-unstable { inherit system; };
          intel = system == "x86_64-linux";

          # The scripts call /opt/obs/venv/bin/python and .../websockify.
          python = pkgs.python3.withPackages (ps: [
            ps.obsws-python
            ps.websockify
            ps.flask
          ]);

          # nixpkgs' libglvnd, libgbm and libva all look for their drivers
          # under /run/opengl-driver, as on NixOS.
          drivers = pkgs.buildEnv {
            name = "opengl-driver";
            paths = [ gfx.mesa ] ++ lib.optional intel gfx.intel-media-driver;
          };

          fonts = pkgs.makeFontsConf {
            fontDirectories = [
              pkgs.dejavu_fonts
              pkgs.noto-fonts-color-emoji
              pkgs.corefonts
            ];
          };

          carhum =
            pkgs.runCommand "carhum"
              {
                nativeBuildInputs = [
                  (pkgs.python3.withPackages (ps: [
                    ps.numpy
                    ps.scipy
                  ]))
                  pkgs.ffmpeg-headless
                ];
              }
              ''
                bash ${./carhum}/render-variants.sh $out
              '';

          # OBS asks the desktop to hold off its screensaver every 30s while
          # streaming; a headless container has none, so answer yes.
          xdgScreensaver = pkgs.writeShellScriptBin "xdg-screensaver" "exit 0";

          supervisordConf = pkgs.writeText "supervisord.conf" ''
            [supervisord]
            nodaemon=true
            user=root
            logfile=/dev/null
            logfile_maxbytes=0
            pidfile=/tmp/supervisord.pid

            [include]
            files = /etc/supervisor/conf.d/*.conf
          '';

          # The fixed paths entrypoint.sh, the start scripts and tripbot's
          # absolute asset paths expect.
          root = pkgs.runCommand "obs-root" { } ''
            mkdir -p $out/opt/obs/bin $out/opt/obs/venv $out/opt/tripbot/assets/carhum \
                     $out/etc/supervisor/conf.d $out/etc/tripbot $out/run
            cp -r ${./config} $out/opt/obs/config
            cp -r ${./script} $out/opt/obs/script
            cp ${./entrypoint.sh} $out/opt/obs/entrypoint.sh
            cp ${./healthcheck.sh} $out/opt/obs/healthcheck.sh
            cp ${./bin/obs-browser-refresh} $out/opt/obs/bin/obs-browser-refresh
            cp ${./bin/obs-scene-check} $out/opt/obs/bin/obs-scene-check
            chmod +x $out/opt/obs/*.sh $out/opt/obs/bin/* $out/opt/obs/script/*.sh
            # Launchers rather than links: python finds its packages from the
            # path it was started by, and a link under /opt hides the env.
            mkdir $out/opt/obs/venv/bin
            for b in python websockify; do
              printf '#!/bin/sh\nexec ${python}/bin/%s "$@"\n' $b > $out/opt/obs/venv/bin/$b
            done
            chmod +x $out/opt/obs/venv/bin/*

            cp -r ${pkgs.novnc}/share/webapps/novnc $out/opt/novnc
            chmod u+w $out/opt/novnc
            echo '<!doctype html><title>OBS noVNC</title><meta http-equiv="refresh" content="0; url=vnc.html?resize=scale&amp;autoconnect=true&amp;reconnect=true">' \
              > $out/opt/novnc/index.html

            cp ${./supervisor}/*.conf $out/etc/supervisor/conf.d/
            cp ${supervisordConf} $out/etc/supervisor/supervisord.conf
            cp ${./assets}/twitch-overlay-left.png ${./assets}/twitch-overlay-right.png $out/opt/tripbot/assets/
            cp ${carhum}/*.flac $out/opt/tripbot/assets/carhum/

            # OBS_VERSION is the release version on tag builds (read under
            # --impure, as image.yml builds); the commit otherwise.
            echo ${
              let v = builtins.getEnv "OBS_VERSION"; in
              if v != "" then v else self.shortRev or self.dirtyShortRev or "dev"
            } > $out/etc/tripbot/version
            echo ${self.rev or self.dirtyRev or "unknown"} > $out/etc/tripbot/sha
            # The commit's time, for /version: every file in the store has
            # its mtime pinned to the epoch, so the image carries its own.
            echo ${toString (self.lastModified or 0)} > $out/etc/tripbot/built_at
            ln -s ${drivers} $out/run/opengl-driver
          '';
        in
        pkgs.dockerTools.streamLayeredImage {
          name = "obs";
          tag = "dev";
          contents = [
            root
            pkgs.dockerTools.usrBinEnv
            pkgs.dockerTools.binSh
            pkgs.dockerTools.caCertificates
            pkgs.dockerTools.fakeNss
          ];
          extraCommands = ''
            mkdir -m 1777 tmp
            mkdir -p root
          '';
          config = {
            Entrypoint = [
              "${pkgs.tini}/bin/tini"
              "--"
              "/opt/obs/entrypoint.sh"
            ];
            Env = [
              "PATH=${
                lib.makeBinPath (
                  [
                    xdgScreensaver
                    gfx.obs-studio
                    pkgs.sway-unwrapped
                    pkgs.swaybg
                    pkgs.wayvnc
                    pkgs.xwayland
                    pkgs.python3Packages.supervisor
                    python
                    pkgs.bashInteractive
                    pkgs.coreutils
                    pkgs.findutils
                    pkgs.gnugrep
                    pkgs.gettext
                    pkgs.jq
                    pkgs.procps
                    # The pod's wait-onscreens init container runs this image.
                    pkgs.curl
                  ]
                  ++ lib.optional intel gfx.libva-utils
                )
              }"
              "HOME=/root"
              "FONTCONFIG_FILE=${fonts}"
            ];
            ExposedPorts = {
              "5900/tcp" = { };
              "4455/tcp" = { };
              "6080/tcp" = { };
              "8080/tcp" = { };
            };
            Healthcheck = {
              Test = [
                "CMD"
                "/opt/obs/healthcheck.sh"
              ];
              Interval = 10000000000;
              # healthcheck.sh ends in obs-scene-check, which waits up to 5 s per
              # WebSocket call; 10 s matches the livenessProbe's timeout.
              Timeout = 10000000000;
              Retries = 3;
            };
          };
        };
    in
    {
      packages = lib.genAttrs [ "x86_64-linux" "aarch64-linux" ] (system: {
        default = image system;
      });
    };
}
