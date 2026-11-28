param([string]$S, [string]$Out)
# Large-PSD test: open (info), flatten to PNG, edit + save PSD; with and without --approve-high-memory. Peak working set sampled every 0.25 s.
$cli = "$S\winbuild\app\photocraft-cli.exe"; $B = "$S\big"
function Invoke-Measured($name, $argList) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $p = Start-Process -FilePath $cli -ArgumentList $argList -PassThru -NoNewWindow -RedirectStandardOutput "$B\o.txt" -RedirectStandardError "$B\e.txt"
  $h = $p.Handle; $peak = 0
  while (-not $p.HasExited) { try { $p.Refresh(); $peak = [Math]::Max($peak, $p.PeakWorkingSet64) } catch {}; Start-Sleep -Milliseconds 250 }
  $p.WaitForExit()
  $err = (Get-Content "$B\e.txt" -ErrorAction SilentlyContinue | Where-Object { $_ -notmatch 'lossy' } | Select-Object -Last 2) -join ' | '
  [pscustomobject]@{ step = $name; exit = $p.ExitCode; seconds = [Math]::Round($sw.Elapsed.TotalSeconds, 1); peak_memory_mb = [int]($peak / 1MB); message = ($err -replace [regex]::Escape($B + '\'), '') }
}
$rows = @()
foreach ($f in Get-ChildItem "$B\*.psd" | Where-Object { $_.Name -notmatch 'saved' } | Sort-Object Length) {
  $mb = [int]($f.Length / 1MB); $n = $f.BaseName
  $rows += Invoke-Measured "$n ($mb MB): open, no flag" @('info', "`"$($f.FullName)`"") | Add-Member -PassThru file_mb $mb
  $rows += Invoke-Measured "$n ($mb MB): open with --approve-high-memory" @('info', "`"$($f.FullName)`"", '--approve-high-memory') | Add-Member -PassThru file_mb $mb
  $rows += Invoke-Measured "$n ($mb MB): flatten to PNG" @('convert', "`"$($f.FullName)`"", "`"$B\$n.png`"", '--approve-high-memory') | Add-Member -PassThru file_mb $mb
  $rows += Invoke-Measured "$n ($mb MB): blur + save PSD" @('run', "`"$($f.FullName)`"", '--cmd', 'filter.blur.gaussianBlur', '--params', '{\"radius\":4}', '--out', "`"$B\$n-saved.psd`"", '--approve-high-memory') | Add-Member -PassThru file_mb $mb
  Remove-Item "$B\$n.png", "$B\$n-saved.psd" -ErrorAction SilentlyContinue
}
$ram = [int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
@{ tested = '2026-11-28'; machine = "Windows 11, $ram GB RAM"; rows = $rows } | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 $Out
$rows | Format-Table step, exit, seconds, peak_memory_mb, message -AutoSize -Wrap
