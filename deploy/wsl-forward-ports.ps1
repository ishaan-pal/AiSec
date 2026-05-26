# Run in Windows PowerShell as Administrator (once per reboot or after WSL IP changes).
# Forwards public ports on Windows → WSL so Caddy can obtain TLS and serve your domain.

$wslIp = (wsl -e hostname -I).Trim().Split()[0]
if (-not $wslIp) {
    Write-Error "Could not read WSL IP. Start WSL first."
    exit 1
}

Write-Host "WSL IP: $wslIp"

function Add-Forward($port) {
    netsh interface portproxy delete v4tov4 listenport=$port listenaddress=0.0.0.0 2>$null
    netsh interface portproxy add v4tov4 listenport=$port listenaddress=0.0.0.0 connectport=$port connectaddress=$wslIp
    Write-Host "Forwarded 0.0.0.0:${port} -> ${wslIp}:${port}"
}

Add-Forward 80
Add-Forward 443

# Allow through Windows Firewall (idempotent-ish)
New-NetFirewallRule -DisplayName "WSL AISec HTTP" -Direction Inbound -LocalPort 80 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "WSL AISec HTTPS" -Direction Inbound -LocalPort 443 -Protocol TCP -Action Allow -ErrorAction SilentlyContinue

netsh interface portproxy show v4tov4
Write-Host ""
Write-Host "Also forward ports 80 and 443 on your router to this PC's LAN IP."
