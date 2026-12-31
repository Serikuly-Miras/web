{
  inputs = {
    nixpkgs.url = "https://channels.nixos.org/nixos-26.11/nixexprs.tar.zst";

    disko = {
      url = "github:nix-community/disko";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    inputs@{ nixpkgs, ... }:
    let
      forAll =
        f:
        nixpkgs.lib.genAttrs [ "aarch64-darwin" "x86_64-linux" ] (
          system: f nixpkgs.legacyPackages.${system}
        );
    in
    {
      formatter = forAll (pkgs: pkgs.nixfmt);

      packages = forAll (pkgs: {
        # nix run .#deploy
        deploy = pkgs.writeShellApplication {
          name = "deploy";
          runtimeInputs = [
            pkgs.rsync
            pkgs.ruff
            pkgs.uv
            pkgs.nixos-rebuild
          ];
          text = ''
            host=web # ssh alias, see ~/.ssh/config
            root="$(git rev-parse --show-toplevel)"

            echo "==> lint + render every page (on this machine)"
            ruff check "$root"
            ruff format --check "$root"
            uv run --locked --directory "$root" python -c "import app.main"

            echo "==> photos -> $host:/var/www/s-miras/gallery"
            rsync -rlp --checksum --delete --exclude=.DS_Store --info=stats1 \
              "$root/static/gallery/" "$host:/var/www/s-miras/gallery/"

            echo "==> system"
            nixos-rebuild switch \
              --flake "$root#web" \
              --target-host "$host" \
              --build-host "$host" \
              --sudo

            # photos are read at startup, and they can change without the app
            ssh "$host" sudo systemctl restart web
          '';
        };
      });

      nixosConfigurations.web = nixpkgs.lib.nixosSystem {
        system = "x86_64-linux";
        modules = [
          inputs.disko.nixosModules.disko
          ./infra/configuration.nix
        ];
      };
    };
}
