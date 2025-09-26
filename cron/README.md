# 股票数据工作日定时任务

## 概述
这个目录包含了股票数据获取的工作日定时任务配置和脚本，在工作日下午5点自动执行。

## 文件说明

### 脚本文件
- `cron.daily/run_stock_data_daily.sh` - 工作日股票数据获取脚本
- `install_cron.sh` - 安装定时任务的脚本
- `test_cron.sh` - 测试定时任务的脚本
- `stock_data_daily.cron` - cron任务配置文件

### 日志文件
- `log/stock_data_daily_YYYY-MM-DD.log` - 工作日执行日志

## 使用方法

### 1. 安装定时任务
```bash
# 进入cron目录
cd /Users/huchenyang/code/stock/cron

# 安装定时任务
./install_cron.sh
```

### 2. 测试定时任务
```bash
# 测试定时任务配置
./test_cron.sh
```

### 3. 查看定时任务
```bash
# 查看当前所有定时任务
crontab -l

# 查看特定任务的日志
tail -f /Users/huchenyang/code/stock/log/stock_data_daily_$(date +%Y-%m-%d).log
```

### 4. 手动执行任务
```bash
# 手动执行一次股票数据获取
/Users/huchenyang/code/stock/cron/cron.daily/run_stock_data_daily.sh
```

## 定时任务配置

### 执行时间
- **时间**：工作日下午5点 (17:00)
- **频率**：工作日执行（周一到周五）
- **cron表达式**：`0 17 * * 1-5`

### 修改执行时间
如果需要修改执行时间，可以编辑cron任务：

```bash
# 编辑cron任务
crontab -e

# 或者重新安装
./install_cron.sh
```

### 常用时间配置示例
- 每天上午9点：`0 9 * * *`
- 每个工作日下午5点：`0 17 * * 1-5`（当前配置）
- 每个工作日上午9点：`0 9 * * 1-5`
- 每小时执行：`0 * * * *`
- 每30分钟执行：`*/30 * * * *`
- 周末执行：`0 17 * * 6,0`

## 日志管理

### 日志文件位置
```
/Users/huchenyang/code/stock/log/stock_data_daily_YYYY-MM-DD.log
```

### 日志内容
- 任务开始和结束时间
- 执行状态（成功/失败）
- 错误信息（如果有）
- 详细的执行过程

### 日志清理
脚本会自动清理30天前的日志文件，无需手动清理。

## 故障排除

### 1. 任务没有执行
```bash
# 检查cron服务状态
sudo launchctl list | grep cron

# 检查任务是否正确安装
crontab -l | grep run_stock_data_daily

# 检查脚本权限
ls -la /Users/huchenyang/code/stock/cron/cron.daily/run_stock_data_daily.sh
```

### 2. 任务执行失败
```bash
# 查看最新日志
tail -f /Users/huchenyang/code/stock/log/stock_data_daily_$(date +%Y-%m-%d).log

# 手动执行测试
/Users/huchenyang/code/stock/cron/cron.daily/run_stock_data_daily.sh
```

### 3. 权限问题
```bash
# 给脚本添加执行权限
chmod +x /Users/huchenyang/code/stock/cron/cron.daily/run_stock_data_daily.sh
chmod +x /Users/huchenyang/code/stock/cron/install_cron.sh
chmod +x /Users/huchenyang/code/stock/cron/test_cron.sh
```

## 注意事项

1. **时区设置**：确保系统时区设置正确
2. **网络连接**：确保服务器有网络连接
3. **磁盘空间**：确保有足够的磁盘空间存储日志
4. **权限问题**：确保脚本有执行权限
5. **虚拟环境**：确保Python虚拟环境配置正确

## 联系信息
- 作者：chenyang
- 创建日期：2025-01-06
- 最后更新：2025-01-06
