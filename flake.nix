{
  description = "Mimicry wearable simulator: MyoWare 2.0 EMG, tinyGSR EDA, MAX30102 PPG, DRV2605L + ERM haptics";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
    in
    {
      devShells = forAllSystems (pkgs: {
        default = pkgs.mkShell {
          packages = [
            (pkgs.python3.withPackages (ps: with ps; [ numpy scipy matplotlib pyyaml ]))
            pkgs.ngspice          # built with XSPICE, which provides the filesource code model
          ];
          shellHook = ''
            export MPLBACKEND=Agg
            echo "mimicry-sim: run  python check_setup.py  once, then  python run.py --list"
          '';
        };
      });
    };
}
