param([string]$S)
$app = "$S\winbuild\app\photocraft-cli.exe"; $T = "$S\clitest"
'[["image.imageSize",{"width":800}]]' | Set-Content -Encoding ascii "$T\actions.json"
function Invoke-Watched($argList, $name) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $p = Start-Process -FilePath $app -ArgumentList $argList -PassThru -NoNewWindow -RedirectStandardOutput "$T\$name.out" -RedirectStandardError "$T\$name.err"
  $conns = @(); $peak = 0
  while (-not $p.HasExited) {
    try { $peak = [Math]::Max($peak, (Get-Process -Id $p.Id -ErrorAction Stop).WorkingSet64) } catch {}
    $conns += Get-NetTCPConnection -OwningProcess $p.Id -ErrorAction SilentlyContinue | ForEach-Object { "$($_.RemoteAddress):$($_.RemotePort)" }
    Start-Sleep -Milliseconds 200
  }
  $p.WaitForExit()
  [pscustomobject]@{ name = $name; exit = $p.ExitCode; seconds = [Math]::Round($sw.Elapsed.TotalSeconds, 2); peakMB = [Math]::Round($peak / 1MB); connections = @($conns | Sort-Object -Unique) }
}
$r = @()
$r += Invoke-Watched @('batch', '--actions', "`"$T\actions.json`"", '--in', "`"$T\in`"", '--out', "`"$T\out`"", '--format', 'jpg', '--quality', '85', '--error-log', "`"$T\errors.txt`"") 'batch'
$r += Invoke-Watched @('batch', '--actions', "`"$T\actions.json`"", '--in', "`"$T\in`"", '--out', "`"$T\out-rec`"", '--format', 'jpg', '--recursive') 'batch-recursive'
$r += Invoke-Watched @('batch', '--actions', "`"$T\actions.json`"", '--in', "`"$T\in`"", '--out', "`"$T\in`"") 'batch-same-folder'
$r += Invoke-Watched @('convert', "`"$T\in\photo1.jpg`"", "`"$T\in\photo1.jpg`"") 'convert-onto-itself'
$r += Invoke-Watched @('batch', '--actions', "`"$T\actions.json`"", '--in', "`"$T\in`"", '--out', "`"$T\out-stop`"", '--format', 'jpg', '--stop-on-error') 'batch-stop-on-error'
$r | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 "$T\runs.json"
$r | Format-Table name, exit, seconds, peakMB, @{n='conns';e={$_.connections -join ' '}} -AutoSize
