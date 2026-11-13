# Starts the test copy of the game with dummy launcher arguments. Always the
# same viewer_id, or the client forgets its account. The Japanese exe name is
# built from character codes so the file stays plain ASCII.
$name = -join ([char]0x30ED, [char]0x30B9, [char]0x30B9, [char]0x30C8)
$dir = 'C:\Games\codegeass'
Start-Process -FilePath (Join-Path $dir "$name.exe") -WorkingDirectory $dir `
  -ArgumentList '/access_token=x', '/viewer_id=1', '/onetime_token=y'