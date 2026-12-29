# 启动开发用 MySQL 实例（用户目录数据目录，无需管理员权限）
# 首次初始化（仅一次）：
#   & "D:\Program Files\MySQL\bin\mysqld.exe" --defaults-file="$env:USERPROFILE\mysql-dev\my.ini" --initialize-insecure --console
$ErrorActionPreference = "Stop"
$base = Join-Path $env:USERPROFILE "mysql-dev"
$ini = Join-Path $base "my.ini"
if (-not (Test-Path $ini)) {
  Write-Error "未找到 $ini，请先创建 my.ini 并用 mysqld --initialize-insecure 初始化数据目录"
  exit 1
}
$conn = Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
  Write-Output "MySQL 已在 3306 端口运行 (PID $($conn.OwningProcess))"
  exit 0
}
$p = Start-Process -FilePath "D:\Program Files\MySQL\bin\mysqld.exe" -ArgumentList "`"--defaults-file=$ini`"" -WindowStyle Hidden -PassThru
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Seconds 1
  if (Get-NetTCPConnection -LocalPort 3306 -State Listen -ErrorAction SilentlyContinue) {
    Write-Output "MySQL 已启动 (PID $($p.Id))"
    exit 0
  }
}
Write-Error "MySQL 启动超时，请查看 $base\mysql.err"
exit 1
