New-NetFirewallRule `
  -DisplayName "GMAO Backend 8000" `
  -Direction Inbound `
  -Protocol TCP `
  -LocalPort 8000 `
  -Action Allow

Write-Host "GMAO firewall rule added for port 8000."
