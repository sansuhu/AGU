#!/bin/bash

# InStock股票系统启动脚本
# 作者: AI Assistant
# 日期: 2025-01-06

echo "🚀 启动InStock股票系统..."

# 检查虚拟环境是否存在
if [ ! -d "venv" ]; then
    echo "❌ 虚拟环境不存在，请先运行: python3 -m venv venv"
    exit 1
fi

# 激活虚拟环境
echo "📦 激活虚拟环境..."
source venv/bin/activate

# 检查Python版本
echo "🐍 Python版本: $(python --version)"

# 检查依赖包
echo "📋 检查依赖包..."
python -c "import talib, pandas, numpy, tornado; print('✅ 核心依赖包检查通过')"

# 检查数据库连接
echo "🗄️ 检查数据库连接..."
python -c "
import instock.lib.database as mdb
try:
    conn = mdb.get_connection()
    if conn:
        print('✅ 数据库连接成功')
        conn.close()
    else:
        print('❌ 数据库连接失败')
except Exception as e:
    print(f'❌ 数据库连接错误: {e}')
"

echo ""
echo "🎯 选择启动模式:"
echo "1. 启动Web服务 (推荐)"
echo "2. 运行数据抓取任务"
echo "3. 启动交易服务"
echo "4. 运行完整任务"
echo ""

read -p "请输入选择 (1-4): " choice

case $choice in
    1)
        echo "🌐 启动Web服务..."
        cd instock/web
        python web_service.py
        ;;
    2)
        echo "📊 运行数据抓取任务..."
        cd instock/job
        python execute_daily_job.py
        ;;
    3)
        echo "💰 启动交易服务..."
        cd instock/trade
        python trade_service.py
        ;;
    4)
        echo "🔄 运行完整任务..."
        cd instock/job
        python execute_daily_job.py
        echo "✅ 数据抓取完成，现在启动Web服务..."
        cd ../web
        python web_service.py
        ;;
    *)
        echo "❌ 无效选择"
        exit 1
        ;;
esac
