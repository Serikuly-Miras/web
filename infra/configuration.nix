{ lib, pkgs, ... }:

let
  user = "web";
  sshKeys = [
    "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMqsNb2pPg1yKwbIjMmfLZkiu1UlIQtoSM0WzDmq3Mth"
  ];
  port = "8000";
  gallery = "/var/www/s-miras/gallery";
  webJail = {
    backend = "auto";
    logpath = "/var/log/caddy/access-s-miras.com.log";
    port = "http,https";
    findtime = "10m";
    bantime = "1d";
  };
  python = pkgs.python3.withPackages (ps: [
    ps.fastapi
    ps.jinja2
    ps.markdown
    ps.uvicorn
  ]);
  source = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../app
      ../content
      ../static
      ../templates
    ];
  };
in
{
  imports = [
    ./hardware-configuration.nix
    ./disko-config.nix
  ];

  boot.loader.grub = {
    enable = true;
    efiSupport = true;
    efiInstallAsRemovable = true;
  };

  zramSwap.enable = true;
  swapDevices = [
    {
      device = "/var/lib/swapfile";
      size = 2048; # MiB
    }
  ];

  networking.hostName = "web";
  # ssh opens its own port
  networking.firewall.allowedTCPPorts = [
    80
    443
  ];

  time.timeZone = "UTC";

  # --- access ---
  users.users.${user} = {
    isNormalUser = true;
    extraGroups = [ "wheel" ];
    openssh.authorizedKeys.keys = sshKeys;
  };
  security.sudo.wheelNeedsPassword = false;

  services.openssh = {
    enable = true;
    settings = {
      PasswordAuthentication = false;
      KbdInteractiveAuthentication = false;
      PermitRootLogin = "no";
    };
  };

  services.fail2ban = {
    enable = true;
    jails = {
      # wrong passwords on the secured api routes
      web-login = {
        filter.Definition = {
          failregex = ''"remote_ip":"<HOST>".*"Authorization":\[.*"status":401,'';
          datepattern = ''"ts":{EPOCH}'';
        };
        settings = webJail // {
          maxretry = 5;
        };
      };
      # scanners looking for things this site never had
      web-probe = {
        filter.Definition = {
          failregex = ''"remote_ip":"<HOST>".*"uri":"[^"]*(?:\.php|/\.env|/\.git|/\.aws|/wp-)[^"]*".*"status":404,'';
          datepattern = ''"ts":{EPOCH}'';
        };
        settings = webJail // {
          maxretry = 3;
        };
      };
    };
  };
  # caddy creates the log that fail2ban reads
  systemd.services.fail2ban.after = [ "caddy.service" ];

  # --- web ---
  services.caddy = {
    enable = true;
    virtualHosts."s-miras.com".extraConfig = ''
      encode zstd gzip
      header Strict-Transport-Security max-age=31536000
      @media path /gallery/* /fonts/*
      header @media Cache-Control "max-age=86400, stale-while-revalidate=31536000"
      @pages not path /gallery/* /fonts/*
      header @pages Cache-Control no-cache
      reverse_proxy 127.0.0.1:${port} {
        # wait out app restarts
        lb_try_duration 10s
      }
    '';
  };

  systemd.services.web = {
    wantedBy = [ "multi-user.target" ];
    after = [ "network.target" ];
    environment.GALLERY = gallery;
    serviceConfig = {
      # API_PASSWORD, without it the secured routes stay locked
      EnvironmentFile = "-/var/lib/web.env";
      ExecStart = "${python}/bin/python -m uvicorn --app-dir ${source} --port ${port} app.main:app";
      DynamicUser = true;
      Restart = "always";
    };
  };

  systemd.tmpfiles.rules = [
    "d /var/www/s-miras  0755 ${user} users -"
    "d ${gallery}  0755 ${user} users -"
  ];

  # --- nix / maintenance ---
  nix.settings = {
    experimental-features = [
      "nix-command"
      "flakes"
    ];
    trusted-users = [
      "root"
      user
    ];
  };
  nix.gc = {
    automatic = true;
    dates = "weekly";
    options = "--delete-older-than 14d";
  };

  environment.systemPackages = with pkgs; [
    rsync
    neovim
  ];

  system.stateVersion = "26.05";
}
