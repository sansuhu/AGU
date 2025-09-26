#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import logging
import os.path
import sys
from datetime import datetime, timedelta
import pandas as pd
import time
import json

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)

import instock.core.tablestructure as tbs
import instock.lib.database as mdb
import instock.core.stockfetch as stf
from instock.core.smart_proxy_manager import SmartProxyManager
from instock.core.crawling.stock_hist_em import stock_zh_a_hist

__author__ = 'chenyang'
__date__ = '2025/1/6'

# 配置日志
def setup_logging():
    """设置日志配置，输出到log文件夹"""
    log_dir = os.path.join(cpath_current, 'log')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, 'optimized_stock_historical_data.log')
    
    # 创建logger
    logger = logging.getLogger('optimized_stock_historical_data')
    logger.setLevel(logging.INFO)
    
    # 避免重复添加handler
    if not logger.handlers:
        # 创建文件handler
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 创建控制台handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # 创建formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加handler到logger
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger

# 初始化日志
logger = setup_logging()

def get_stock_historical_data_optimized(symbol, start_date, end_date=None, adjust='qfq'):
    """
    获取单只股票的历史数据（优化版 - 智能代理 + 跳过已更新）
    
    Args:
        symbol (str): 股票代码，如 '000001'
        start_date (str): 开始日期，格式 'YYYYMMDD'，如 '20240101'
        end_date (str, optional): 结束日期，格式 'YYYYMMDD'，如 '20241231'。默认为当前日期
        adjust (str): 复权类型，'qfq'(前复权), 'hfq'(后复权), ''(不复权)
    
    Returns:
        pd.DataFrame: 历史数据DataFrame，失败时返回None
    """
    if end_date is None:
        end_date = datetime.now().strftime('%Y%m%d')
    
    logger.info(f"📊 开始获取股票 {symbol} 的历史数据（优化版）")
    logger.info(f"📅 日期范围: {start_date} 到 {end_date}")
    logger.info(f"🔄 复权类型: {adjust}")
    
    try:
        # 先检查是否应该跳过（避免重复检查）
        proxy_manager = SmartProxyManager()
        if proxy_manager.is_stock_updated(symbol) and not proxy_manager.is_stock_failed(symbol):
            logger.info(f"⏭️  股票 {symbol} 已经更新过，跳过获取历史数据")
            return None  # 返回None表示跳过，而不是空DataFrame
        
        # 获取历史数据（内部已包含智能代理和跳过逻辑）
        logger.info("📊 正在获取历史数据...")
        data = stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=adjust
        )
        
        if data is None:
            logger.warning(f"⚠️  获取历史数据失败，股票代码: {symbol}")
            return None
        elif len(data.index) == 0:
            logger.warning(f"⚠️  获取到的历史数据为空，股票代码: {symbol}")
            # 记录空数据，这通常表示IP被限制
            proxy_manager.record_empty_data()
            return None
        
        logger.info(f"✅ 成功获取历史数据，共 {len(data.index)} 条记录")
        logger.info(f"📊 数据列: {list(data.columns)}")
        logger.info(f"📅 数据日期范围: {data.index[0]} 到 {data.index[-1]}")
        
        return data
        
    except Exception as e:
        error_str = str(e)
        logger.error(f"❌ 获取历史数据失败: {error_str}")
        logger.error(f"📅 股票代码: {symbol}")
        logger.error(f"📅 日期范围: {start_date} 到 {end_date}")
        
        return None

def save_stock_historical_data_optimized(symbol, data, start_date, end_date=None, table_name=None, stock_name=None):
    """
    保存股票历史数据到数据库（优化版）
    
    Args:
        symbol (str): 股票代码
        data (pd.DataFrame): 历史数据DataFrame
        start_date (str): 开始日期，格式 'YYYYMMDD'
        end_date (str, optional): 结束日期，格式 'YYYYMMDD'
        table_name (str, optional): 目标表名，默认为历史数据表
        stock_name (str, optional): 股票名称
    """
    start_time = datetime.now()
    logger.info(f"🚀 开始保存股票 {symbol} 的历史数据到数据库（优化版）")
    logger.info(f"⏰ 开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    if data is None or len(data.index) == 0:
        logger.error(f"❌ 历史数据为空，无法保存，股票代码: {symbol}")
        return False
    
    try:
        # 数据库操作
        logger.info("🗄️  开始数据库操作...")
        
        if table_name is None:
            table_name = tbs.TABLE_CN_STOCK_SPOT['name']
        
        logger.info(f"📋 目标表: {table_name}")
        
        # 删除老数据
        if mdb.checkTableIsExist(table_name):
            logger.info(f"🗑️  删除表中股票代码为 {symbol} 的旧数据...")
            del_sql = f"DELETE FROM `{table_name}` WHERE `code` = '{symbol}' AND `date` BETWEEN '{start_date}' AND '{end_date}'"
            mdb.executeSql(del_sql)
            logger.info("✅ 旧数据删除完成")
            cols_type = None
        else:
            logger.info("📝 表不存在，将创建新表...")
            cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_SPOT['columns'])
        
        # 准备数据
        logger.info("🔧 准备数据格式...")
        # 将历史数据字段映射到cn_stock_spot表字段
        data = data.rename(columns={
            '日期': 'date',
            '开盘': 'open_price', 
            '收盘': 'new_price',
            '最高': 'high_price',
            '最低': 'low_price',
            '成交量': 'volume',
            '成交额': 'deal_amount',
            '振幅': 'amplitude',
            '涨跌幅': 'change_rate',
            '涨跌额': 'ups_downs',
            '换手率': 'turnoverrate'
        })
        
        # 添加股票代码列
        data['code'] = symbol
        
        # 添加股票名称列（如果提供了股票名称）
        if stock_name:
            data['name'] = stock_name
        else:
            # 尝试从JSON文件读取股票名称
            try:
                json_file = os.path.join(cpath_current, 'log', 'stock_codes_names.json')
                if os.path.exists(json_file):
                    with open(json_file, 'r', encoding='utf-8') as f:
                        stock_names = json.load(f)
                    if symbol in stock_names:
                        data['name'] = stock_names[symbol]
                        logger.info(f"📝 从JSON文件读取到股票名称: {stock_names[symbol]}")
                    else:
                        data['name'] = symbol  # 如果没有找到名称，使用代码作为名称
                        logger.warning(f"⚠️  未找到股票 {symbol} 的名称，使用代码作为名称")
                else:
                    data['name'] = symbol
                    logger.warning(f"⚠️  JSON文件不存在，使用代码作为名称")
            except Exception as e:
                data['name'] = symbol
                logger.warning(f"⚠️  读取股票名称失败: {e}，使用代码作为名称")
        
        # 设置列顺序以匹配cn_stock_spot表
        spot_columns = list(tbs.TABLE_CN_STOCK_SPOT['columns'].keys())
        # 只保留历史数据中存在的字段
        available_columns = [col for col in spot_columns if col in data.columns]
        data = data[available_columns]
        
        # 插入新数据
        logger.info("💾 正在插入历史数据到数据库...")
        mdb.insert_db_from_df(data, table_name, cols_type, False, "`code`")
        
        # 计算耗时
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        logger.info(f"🎉 历史数据保存完成！")
        logger.info(f"📊 数据统计: 共 {len(data.index)} 条记录")
        logger.info(f"📅 股票代码: {symbol}")
        logger.info(f"📅 日期范围: {data.index[0]} 到 {data.index[-1]}")
        logger.info(f"⏱️  总耗时: {duration:.2f} 秒")
        logger.info(f"⏰ 完成时间: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 保存历史数据到数据库失败: {str(e)}")
        return False

def get_and_save_stock_historical_data_optimized(symbol, start_date, end_date=None, adjust='qfq', table_name=None, stock_name=None):
    """
    获取并保存股票历史数据到数据库（优化版 - 保持向后兼容）
    
    Args:
        symbol (str): 股票代码
        start_date (str): 开始日期，格式 'YYYYMMDD'
        end_date (str, optional): 结束日期，格式 'YYYYMMDD'
        adjust (str): 复权类型
        table_name (str, optional): 目标表名，默认为历史数据表
        stock_name (str, optional): 股票名称
    """
    # 获取历史数据
    data = get_stock_historical_data_optimized(symbol, start_date, end_date, adjust)
    
    if data is None:
        logger.error(f"❌ 获取历史数据失败，股票代码: {symbol}")
        return False
    
    # 保存历史数据
    return save_stock_historical_data_optimized(symbol, data, start_date, end_date, table_name, stock_name)

def get_stock_codes_from_database(date=None):
    """
    从数据库中读取指定日期的股票代码列表
    
    Args:
        date (str, optional): 日期，格式 'YYYY-MM-DD'。默认为当前日期
    
    Returns:
        dict: 股票代码和名称的字典
    """
    if date is None:
        date = datetime.now().strftime('%Y-%m-%d')
    
    logger.info(f"🔍 从数据库中读取 {date} 的股票代码列表...")
    
    try:
        # 获取股票实时行情表名
        table_name = tbs.TABLE_CN_STOCK_SPOT['name']
        logger.info(f"📋 查询表: {table_name}")
        
        # 检查表是否存在
        if not mdb.checkTableIsExist(table_name):
            logger.error(f"❌ 表 {table_name} 不存在")
            return {}
        
        # 首先查看数据库中有哪些日期的数据
        logger.info("🔍 先查看数据库中有哪些日期的数据...")
        check_sql = f"SELECT DISTINCT date FROM `{table_name}` ORDER BY date DESC LIMIT 10"
        logger.info(f"🔧 执行检查SQL: {check_sql}")
        
        check_result = mdb.executeSqlFetch(check_sql)
        if check_result:
            logger.info(f"📊 数据库中的日期: {[row[0] for row in check_result]}")
        else:
            logger.warning("⚠️  数据库中没有任何数据")
            return {}
        
        # 查询指定日期的股票代码和名称
        sql = f"SELECT DISTINCT code, name FROM `{table_name}` WHERE date = '{date}' ORDER BY code"
        logger.info(f"🔧 执行查询SQL: {sql}")
        
        result = mdb.executeSqlFetch(sql)
        
        if result is None or len(result) == 0:
            logger.warning(f"⚠️  未找到 {date} 的股票数据")
            
            # 尝试查找最近的日期
            logger.info("🔍 尝试查找最近的日期...")
            recent_sql = f"SELECT DISTINCT date FROM `{table_name}` ORDER BY date DESC LIMIT 1"
            recent_result = mdb.executeSqlFetch(recent_sql)
            
            if recent_result:
                recent_date = recent_result[0][0]
                logger.info(f"📅 最近的日期是: {recent_date}")
                logger.info(f"🔄 尝试使用最近日期 {recent_date} 查询...")
                
                # 使用最近的日期重新查询
                sql = f"SELECT DISTINCT code, name FROM `{table_name}` WHERE date = '{recent_date}' ORDER BY code"
                logger.info(f"🔧 执行重新查询SQL: {sql}")
                result = mdb.executeSqlFetch(sql)
                
                if result and len(result) > 0:
                    logger.info(f"✅ 使用最近日期 {recent_date} 成功查询到数据")
                else:
                    logger.error(f"❌ 即使使用最近日期 {recent_date} 也未查询到数据")
                    return {}
            else:
                logger.error("❌ 数据库中没有任何日期数据")
                return {}
        
        # 提取股票代码和名称
        stock_info = {}
        for row in result:
            code, name = row[0], row[1]
            stock_info[code] = name
        
        codes = list(stock_info.keys())
        
        logger.info(f"✅ 成功读取到 {len(codes)} 只股票代码和名称")
        logger.info(f"📊 股票代码示例: {codes[:10]}...")  # 显示前10个代码
        
        # 保存股票代码和名称到JSON文件
        json_file = os.path.join(cpath_current, 'log', 'stock_codes_names.json')
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(stock_info, f, ensure_ascii=False, indent=2)
        logger.info(f"💾 股票代码和名称已保存到: {json_file}")
        return stock_info
        
    except Exception as e:
        logger.error(f"❌ 从数据库读取股票代码失败: {str(e)}")
        return {}

def update_stock_status_json(symbol, stock_name, status, message, data_count, json_file_path):
    """
    更新股票状态JSON文件
    
    Args:
        symbol (str): 股票代码
        stock_name (str): 股票名称
        status (str): 状态 'success'/'failed'/'no_data'/'skipped'
        message (str): 状态消息
        data_count (int): 数据条数
        json_file_path (str): JSON文件路径
    """
    try:
        from datetime import datetime
        
        # 读取现有数据
        if os.path.exists(json_file_path):
            with open(json_file_path, 'r', encoding='utf-8') as f:
                status_data = json.load(f)
        else:
            status_data = {
                'update_time': '',
                'total_stocks': 0,
                'success_count': 0,
                'failed_count': 0,
                'no_data_count': 0,
                'skipped_count': 0,
                'success_rate': 0.0,
                'stocks': {}
            }
        
        # 确保所有必要的字段都存在
        if 'skipped_count' not in status_data:
            status_data['skipped_count'] = 0
        
        # 更新统计信息
        status_data['update_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 如果是新股票，增加总数
        if symbol not in status_data['stocks']:
            status_data['total_stocks'] += 1
        
        # 更新股票状态
        old_status = status_data['stocks'].get(symbol, {}).get('status', '')
        if old_status != status:
            # 减少旧状态计数
            if old_status == 'success':
                status_data['success_count'] = max(0, status_data['success_count'] - 1)
            elif old_status == 'failed':
                status_data['failed_count'] = max(0, status_data['failed_count'] - 1)
            elif old_status == 'no_data':
                status_data['no_data_count'] = max(0, status_data['no_data_count'] - 1)
            elif old_status == 'skipped':
                status_data['skipped_count'] = max(0, status_data['skipped_count'] - 1)
            
            # 增加新状态计数
            if status == 'success':
                status_data['success_count'] += 1
            elif status == 'failed':
                status_data['failed_count'] += 1
            elif status == 'no_data':
                status_data['no_data_count'] += 1
            elif status == 'skipped':
                status_data['skipped_count'] += 1
        
        # 更新股票信息
        status_data['stocks'][symbol] = {
            'name': stock_name,
            'status': status,
            'message': message,
            'data_count': data_count,
            'update_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # 计算成功率
        if status_data['total_stocks'] > 0:
            status_data['success_rate'] = round((status_data['success_count'] / status_data['total_stocks']) * 100, 2)
        
        # 保存到文件
        with open(json_file_path, 'w', encoding='utf-8') as f:
            json.dump(status_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"📝 股票 {symbol} 状态已更新到JSON文件: {status}")
        
    except Exception as e:
        logger.error(f"❌ 更新股票状态JSON失败: {str(e)}")

def main_optimized(start_date="2022-01-01", end_date=None):
    """
    主函数 - 优化版：智能代理IP复用 + 跳过已更新股票
    
    Args:
        start_date (str): 开始日期，格式 'YYYY-MM-DD'，如 '2022-01-01'
        end_date (str, optional): 结束日期，格式 'YYYY-MM-DD'。默认为当前日期
    """
    # 如果没有指定结束日期，使用当前日期
    if end_date is None:
        end_date = datetime.now().strftime('%Y-%m-%d')
    
    # 转换日期格式为 YYYYMMDD
    start_date_formatted = start_date.replace('-', '')
    end_date_formatted = end_date.replace('-', '')
    
    logger.info("=" * 80)
    logger.info("🚀 优化版：智能代理IP复用 + 跳过已更新股票")
    logger.info("=" * 80)
    logger.info(f"📅 开始日期: {start_date} -> {start_date_formatted}")
    logger.info(f"📅 结束日期: {end_date} -> {end_date_formatted}")
    logger.info(f"🔄 复权类型: qfq")
    
    # 设置JSON文件路径
    json_file_path = os.path.join(cpath_current, 'log', 'stock_update_status.json')
    
    # 获取智能代理管理器
    proxy_manager = SmartProxyManager()
    
    # 先获取失败的股票列表，优先处理
    logger.info("🔍 检查是否有失败的股票需要重新处理...")
    failed_stocks = proxy_manager.get_failed_stocks()
    
    # 获取数据库中的股票代码和名称
    logger.info("🔍 从数据库获取股票代码和名称...")
    stock_info = get_stock_codes_from_database()
    if not stock_info:
        logger.error("❌ 未获取到任何股票代码，无法继续")
        return
    
    # 如果有失败的股票，优先处理它们
    if failed_stocks:
        logger.info(f"🔄 发现 {len(failed_stocks)} 只失败的股票，优先重新处理")
        # 将失败的股票添加到处理列表的前面
        failed_symbols = [stock['symbol'] for stock in failed_stocks]
        # 从stock_info中提取失败的股票信息
        failed_stock_info = {symbol: stock_info.get(symbol, symbol) for symbol in failed_symbols if symbol in stock_info}
        # 合并失败的股票和剩余的股票
        remaining_stocks = {symbol: name for symbol, name in stock_info.items() if symbol not in failed_symbols}
        stock_info = {**failed_stock_info, **remaining_stocks}
        logger.info(f"📋 处理顺序：先处理 {len(failed_stock_info)} 只失败股票，再处理 {len(remaining_stocks)} 只其他股票")
    else:
        logger.info("✅ 没有发现失败的股票，按正常顺序处理")
    
    codes = list(stock_info.keys())
    logger.info(f"✅ 成功获取 {len(codes)} 只股票代码和名称")
    
    # 初始化统计变量
    total_stocks = len(codes)
    success_count = 0
    failed_count = 0
    no_data_count = 0
    skipped_count = 0
    
    # 开始处理每只股票
    start_time = time.time()
    logger.info("=" * 80)
    logger.info("🚀 开始按个股分别处理历史数据（优化版）...")
    logger.info("=" * 80)
    
    for i, symbol in enumerate(codes, 1):
        stock_name = stock_info[symbol]
        
        # 检查是否是失败的股票
        is_failed_stock = proxy_manager.is_stock_failed(symbol)
        status_prefix = "🔄 重新处理" if is_failed_stock else "📊 处理"
        
        logger.info(f"{status_prefix}进度: {i}/{total_stocks} - 股票 {symbol} ({stock_name})")
        if is_failed_stock:
            logger.info(f"⚠️  这是之前失败的股票，正在重新尝试...")
        logger.info("-" * 60)
        
        # 检查是否已经更新过（失败的股票除外）
        if proxy_manager.is_stock_updated(symbol) and not is_failed_stock:
            logger.info(f"⏭️  股票 {symbol} 已经更新过，跳过")
            skipped_count += 1
            update_stock_status_json(
                symbol=symbol,
                stock_name=stock_name,
                status='skipped',
                message='股票已经更新过，跳过处理',
                data_count=0,
                json_file_path=json_file_path
            )
            continue
        
        # 处理单只股票：获取历史数据并立即保存
        try:
            # 获取历史数据
            data = get_stock_historical_data_optimized(symbol, start_date_formatted, end_date_formatted, 'qfq')
            
            if data is None:
                # 检查是否是因为跳过而返回None
                is_updated_check = proxy_manager.is_stock_updated(symbol)
                is_failed_check = proxy_manager.is_stock_failed(symbol)
                
                if is_updated_check and not is_failed_check:
                    # 股票已经更新过，跳过处理（状态已在get_stock_historical_data_optimized中更新）
                    logger.info(f"✅ 股票 {symbol} 正确跳过（已更新过）")
                    skipped_count += 1
                else:
                    logger.warning(f"⚠️  股票 {symbol} 未获取到历史数据")
                    no_data_count += 1
                    update_stock_status_json(
                        symbol=symbol,
                        stock_name=stock_name,
                        status='no_data',
                        message='未获取到历史数据',
                        data_count=0,
                        json_file_path=json_file_path
                    )
                continue
            elif len(data.index) == 0:
                logger.warning(f"⚠️  股票 {symbol} 获取到空数据")
                no_data_count += 1
                update_stock_status_json(
                    symbol=symbol,
                    stock_name=stock_name,
                    status='no_data',
                    message='获取到空数据',
                    data_count=0,
                    json_file_path=json_file_path
                )
                continue
            
            # 立即保存到数据库
            success = save_stock_historical_data_optimized(
                symbol=symbol,
                data=data,
                start_date=start_date_formatted,
                end_date=end_date_formatted,
                stock_name=stock_name
            )
            
            if success:
                success_count += 1
                logger.info(f"✅ 股票 {symbol} 处理成功")
                update_stock_status_json(
                    symbol=symbol,
                    stock_name=stock_name,
                    status='success',
                    message='数据获取并保存成功',
                    data_count=len(data.index),
                    json_file_path=json_file_path
                )
                # 标记为已更新
                proxy_manager.mark_stock_updated(symbol)
            else:
                failed_count += 1
                logger.error(f"❌ 股票 {symbol} 处理失败")
                update_stock_status_json(
                    symbol=symbol,
                    stock_name=stock_name,
                    status='failed',
                    message='数据库保存失败',
                    data_count=len(data.index) if data is not None else 0,
                    json_file_path=json_file_path
                )
        
        except Exception as e:
            failed_count += 1
            logger.error(f"❌ 股票 {symbol} 处理异常: {str(e)}")
            update_stock_status_json(
                symbol=symbol,
                stock_name=stock_name,
                status='failed',
                message=f'处理异常: {str(e)}',
                data_count=0,
                json_file_path=json_file_path
            )
        
        # 添加小间隔，避免请求过于频繁
        time.sleep(0.2)
        
        # 每处理10只股票输出一次进度
        if i % 10 == 0:
            logger.info("=" * 60)
            logger.info(f"📊 当前进度: {i}/{total_stocks} ({i/total_stocks*100:.1f}%)")
            logger.info(f"✅ 成功: {success_count} 只")
            logger.info(f"❌ 失败: {failed_count} 只")
            logger.info(f"⚠️  无数据: {no_data_count} 只")
            logger.info(f"⏭️  跳过: {skipped_count} 只")
            logger.info(f"📈 当前成功率: {(success_count/i)*100:.1f}%")
            
            # 显示代理信息
            proxy_info = proxy_manager.get_proxy_info()
            if proxy_info:
                logger.info(f"🌐 当前代理: {proxy_info['server']} (剩余: {proxy_info['remaining_seconds']}秒, 请求: {proxy_info['request_count']}次)")
            logger.info("=" * 60)
    
    # 计算总耗时
    end_time = time.time()
    total_duration = end_time - start_time
    processed_stocks = success_count + failed_count + no_data_count + skipped_count
    
    # 输出最终统计
    logger.info("=" * 80)
    logger.info("🎉 所有股票处理完成！")
    logger.info("=" * 80)
    logger.info(f"📊 最终统计:")
    logger.info(f"   📈 总股票数: {total_stocks}")
    logger.info(f"   ✅ 成功: {success_count} 只")
    logger.info(f"   ❌ 失败: {failed_count} 只")
    logger.info(f"   ⚠️  无数据: {no_data_count} 只")
    logger.info(f"   ⏭️  跳过: {skipped_count} 只")
    logger.info(f"   📈 成功率: {(success_count/total_stocks)*100:.1f}%")
    logger.info(f"   ⏱️  总耗时: {total_duration:.2f} 秒")
    logger.info(f"   ⚡ 平均每只股票: {total_duration/total_stocks:.2f} 秒")
    logger.info("=" * 80)
    
    # 输出JSON文件信息
    logger.info(f"📝 股票状态已保存到JSON文件: {json_file_path}")
    
    # 读取并显示JSON文件内容
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            status_data = json.load(f)
        logger.info("📋 JSON文件统计信息:")
        logger.info(f"   📅 更新时间: {status_data.get('update_time', '未知')}")
        logger.info(f"   📈 总股票数: {status_data.get('total_stocks', 0)}")
        logger.info(f"   ✅ 成功数: {status_data.get('success_count', 0)}")
        logger.info(f"   ❌ 失败数: {status_data.get('failed_count', 0)}")
        logger.info(f"   ⚠️  无数据数: {status_data.get('no_data_count', 0)}")
        logger.info(f"   ⏭️  跳过数: {status_data.get('skipped_count', 0)}")
        logger.info(f"   📈 成功率: {status_data.get('success_rate', 0)}%")
    except Exception as e:
        logger.error(f"❌ 读取JSON文件失败: {str(e)}")
    
    logger.info("=" * 80)


# main函数入口
if __name__ == '__main__':
    main_optimized(start_date="2022-01-01", end_date="2025-09-24")  # 指定日期范围
