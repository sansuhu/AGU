#!/bin/bash

# 股票数据每日获取任务
# 执行时间：每天下午5点
# 作者：chenyang
# 日期：2025-01-06

# 设置工作目录
WORK_DIR="/Users/huchenyang/code/stock"
LOG_DIR="/Users/huchenyang/code/stock/log"
PYTHON_PATH="/Users/huchenyang/code/stock/venv/bin/python"
SCRIPT_PATH="/Users/huchenyang/code/stock/instock/job/basic_data_daily_job.py"

# 创建日志目录
mkdir -p "$LOG_DIR"

# 获取当前日期
DATE=$(date +%Y-%m-%d)
TIMESTAMP=$(date +%Y-%m-%d_%H:%M:%S)

# 日志文件路径
LOG_FILE="$LOG_DIR/stock_data_daily_$DATE.log"

echo "=========================================" >> "$LOG_FILE"
echo "开始执行股票数据获取任务 - $TIMESTAMP" >> "$LOG_FILE"
echo "=========================================" >> "$LOG_FILE"

# 切换到工作目录
cd "$WORK_DIR" || {
    echo "错误：无法切换到工作目录 $WORK_DIR" >> "$LOG_FILE"
    exit 1
}

# 激活虚拟环境并执行脚本
source venv/bin/activate 2>> "$LOG_FILE" || {
    echo "错误：无法激活虚拟环境" >> "$LOG_FILE"
    exit 1
}

# 执行股票数据获取任务
echo "正在执行股票数据获取任务..." >> "$LOG_FILE"
$PYTHON_PATH "$SCRIPT_PATH" >> "$LOG_FILE" 2>&1

# 检查执行结果
if [ $? -eq 0 ]; then
    echo "股票数据获取任务执行成功 - $(date +%Y-%m-%d_%H:%M:%S)" >> "$LOG_FILE"
else
    echo "股票数据获取任务执行失败 - $(date +%Y-%m-%d_%H:%M:%S)" >> "$LOG_FILE"
fi

echo "=========================================" >> "$LOG_FILE"
echo "股票数据获取任务结束 - $(date +%Y-%m-%d_%H:%M:%S)" >> "$LOG_FILE"
echo "=========================================" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"

# 清理旧日志文件（保留最近30天）
find "$LOG_DIR" -name "stock_data_daily_*.log" -mtime +30 -delete 2>/dev/null

exit 0
