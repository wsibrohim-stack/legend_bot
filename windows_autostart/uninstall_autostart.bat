@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = Join-Path ([Environment]::GetFolderPath('Startup')) 'Legend917Bot.lnk'; if (Test-Path $p) { Remove-Item $p -Force; Write-Output 'OK: avtomatik ishga tushirish o''chirildi.' } else { Write-Output 'Topilmadi: avtomatik ishga tushirish allaqachon o''chirilgan.' }"
pause
