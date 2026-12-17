@echo off
rem Dividend-rotation paper rebalance, monthly on day 1.
rem Depends on the dividend screener; push2 -> akshare -> datacenter+Tencent fallback.
rem Failure now exits non-zero so scheduler result reflects it (2026-12 fix).
cd /d E:\github\ashare-monitor
set NO_PROXY=eastmoney.com,sinajs.cn,qq.com,gtimg.cn,cninfo.com.cn
set EXE="E:\github\ashare-monitor\.venv\Scripts\ashare-monitor.exe"
set LOG=E:\github\ashare-monitor\logs\cron_paper_rebalance.log
echo === %DATE% %TIME% paper-rebalance start === >> %LOG%
%EXE% strategy rebalance --paper >> %LOG% 2>&1
set RC=%ERRORLEVEL%
echo === %DATE% %TIME% paper-rebalance done (rc=%RC%) === >> %LOG%
exit /b %RC%
