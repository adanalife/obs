`/version` reports the image's commit time as `built_at` again; the Nix-built image answered `1970-01-01T00:00:01` because the store pins file mtimes to the epoch.
