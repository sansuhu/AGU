#!/bin/bash

# 安装股票数据工作日获取定时任务
# 作者：chenyang
# 日期：2025-01-06

echo "正在安装股票数据工作日获取定时任务..."

# 检查cron服务是否运行
if ! pgrep -x "cron" > /dev/null; then
    echo "启动cron服务..."
    sudo launchctl load -w /System/Library/LaunchDaemons/com.vixie.cron.plist 2>/dev/null || {
        echo "警告：无法启动cron服务，请手动启动"
    }
fi

# 备份现有的crontab
echo "备份现有crontab..."
crontab -l > /tmp/crontab_backup_$(date +%Y%m%d_%H%M%S).txt 2>/dev/null

# 添加新的定时任务
echo "添加股票数据工作日获取定时任务..."
(crontab -l 2>/dev/null; echo "# 股票数据工作日获取任务 - $(date +%Y-%m-%d)"; echo "0 17 * * 1-5 /Users/huchenyang/code/stock/cron/cron.daily/run_stock_data_daily.sh") | crontab -

# 验证安装
echo "验证定时任务安装..."
crontab -l | grep "run_stock_data_daily.sh"

if [ $? -eq 0 ]; then
    echo "✅ 定时任务安装成功！"
    echo "📅 任务将在工作日下午5点执行（周一到周五）"
    echo "📝 日志文件位置：/Users/huchenyang/code/stock/log/stock_data_daily_YYYY-MM-DD.log"
    echo ""
    echo "查看当前所有定时任务："
    crontab -l
else
    echo "❌ 定时任务安装失败！"
    exit 1
fi
