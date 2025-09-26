#!/usr/local/bin/python3
# -*- coding: utf-8 -*-

import logging
import os.path
import sys
from datetime import datetime

cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
import instock.lib.run_template as runt
import instock.core.tablestructure as tbs
import instock.lib.database as mdb
import instock.core.stockfetch as stf
from instock.core.singleton_stock import stock_data
from instock.core.singleton_proxy import get_fresh_proxy_for_request

__author__ = 'myh '
__date__ = '2023/3/10 '

# 配置日志
def setup_logging():
    """设置日志配置，输出到log文件夹"""
    log_dir = os.path.join(cpath_current, 'log')
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, 'stock_basic_data.log')
    
    # 创建logger
    logger = logging.getLogger('stock_basic_data')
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


# 股票实时行情数据。
def save_nph_stock_spot_data(date, before=True):
    # if before:
    #     return
    
    # 确保日期格式正确
    if isinstance(date, str):
        try:
            # 将字符串日期转换为datetime对象
            date_obj = datetime.strptime(date, "%Y-%m-%d")
            logger.info(f"📅 输入日期字符串: {date} -> 转换为datetime对象: {date_obj}")
        except ValueError as e:
            logger.error(f"❌ 日期格式错误: {date}, 错误: {e}")
            return
    else:
        date_obj = date
        logger.info(f"📅 输入日期对象: {date_obj}")
    
    start_time = datetime.now()
    logger.info(f"🚀 开始获取股票实时行情数据，日期: {date}")
    logger.info(f"⏰ 开始时间: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    max_retries = 3  # 最大重试次数
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            logger.info(f"📡 第 {retry_count + 1} 次尝试获取股票数据...")
            
            # 获取代理IP
            logger.info("🔍 正在获取代理IP...")
            proxy = get_fresh_proxy_for_request()
            if proxy:
                logger.info(f"✅ 成功获取代理IP: {proxy}")
            else:
                logger.warning("⚠️  未获取到代理IP，将使用直连")
            
            # 临时设置代理到全局代理管理器，确保底层请求使用代理
            logger.info("🔧 正在配置代理设置...")
            from instock.core.singleton_proxy import proxys
            proxy_instance = proxys()
            original_proxy = None
            
            # 保存原始代理设置
            if hasattr(proxy_instance, 'current_proxy'):
                original_proxy = proxy_instance.current_proxy
            
            # 设置新的代理
            if proxy:
                proxy_instance.current_proxy = proxy
                logger.info("✅ 代理设置完成")
            else:
                logger.info("ℹ️  使用直连模式")
            
            try:
                # 获取股票数据
                logger.info("📊 正在获取股票数据...")
                data = stock_data(date_obj).get_data()
                
                if data is None or len(data.index) == 0:
                    logger.warning(f"⚠️  获取到的数据为空，日期: {date}")
                    return

                logger.info(f"✅ 成功获取股票数据，共 {len(data.index)} 条记录")
                
                # 数据库操作
                logger.info("🗄️  开始数据库操作...")
                table_name = tbs.TABLE_CN_STOCK_SPOT['name']
                logger.info(f"📋 目标表: {table_name}")
                
                # 删除老数据
                if mdb.checkTableIsExist(table_name):
                    logger.info(f"🗑️  删除表中日期为 {date} 的旧数据...")
                    del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
                    mdb.executeSql(del_sql)
                    logger.info("✅ 旧数据删除完成")
                    cols_type = None
                else:
                    logger.info("📝 表不存在，将创建新表...")
                    cols_type = tbs.get_field_types(tbs.TABLE_CN_STOCK_SPOT['columns'])

                # 插入新数据
                logger.info("💾 正在插入新数据到数据库...")
                mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
                
                # 计算耗时
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                
                # 成功获取数据，记录日志并退出重试循环
                logger.info(f"🎉 股票数据获取完成！")
                logger.info(f"📊 数据统计: 共 {len(data.index)} 条记录")
                logger.info(f"⏱️  总耗时: {duration:.2f} 秒")
                logger.info(f"⏰ 完成时间: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
                break
                
            finally:
                # 恢复原始代理设置
                logger.info("🔄 恢复原始代理设置...")
                if hasattr(proxy_instance, 'current_proxy'):
                    proxy_instance.current_proxy = original_proxy
                logger.info("✅ 代理设置已恢复")
            
        except Exception as e:
            retry_count += 1
            logger.error(f"❌ 第 {retry_count} 次尝试失败: {str(e)}")
            
            if retry_count < max_retries:
                logger.info(f"🔄 准备进行第 {retry_count + 1} 次重试，获取新代理IP...")
                # 强制获取新的代理IP
                try:
                    logger.info("🔄 正在获取新的代理IP...")
                    from instock.core.singleton_proxy import proxys
                    proxy_instance = proxys()
                    if hasattr(proxy_instance, 'force_update_proxy'):
                        proxy_instance.force_update_proxy()
                        logger.info("✅ 新代理IP获取完成")
                except Exception as proxy_e:
                    logger.warning(f"⚠️  获取新代理IP失败: {proxy_e}")
            else:
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                logger.error(f"💥 已达到最大重试次数 {max_retries}，跳过当前股票数据获取")
                logger.error(f"📅 日期: {date}")
                logger.error(f"⏱️  总耗时: {duration:.2f} 秒")
                logger.error(f"⏰ 失败时间: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
                break


# # 基金实时行情数据。
# def save_nph_etf_spot_data(date, before=True):
#     if before:
#         return
#     # 股票列表
#     try:
#         data = stf.fetch_etfs(date)
#         if data is None or len(data.index) == 0:
#             return

#         table_name = tbs.TABLE_CN_ETF_SPOT['name']
#         # 删除老数据。
#         if mdb.checkTableIsExist(table_name):
#             del_sql = f"DELETE FROM `{table_name}` where `date` = '{date}'"
#             mdb.executeSql(del_sql)
#             cols_type = None
#         else:
#             cols_type = tbs.get_field_types(tbs.TABLE_CN_ETF_SPOT['columns'])

#         mdb.insert_db_from_df(data, table_name, cols_type, False, "`date`,`code`")
#     except Exception as e:
#         logging.error(f"basic_data_daily_job.save_nph_etf_spot_data处理异常：{e}")



def main():
    runt.run_with_args(save_nph_stock_spot_data)
    # runt.run_with_args(save_nph_etf_spot_data)  # ETF数据暂时注释

# main函数入口
if __name__ == '__main__':
    # 使用当前日期进行测试
    from datetime import datetime
    current_date = datetime.now().strftime("%Y-%m-%d")
    logger.info(f"使用当前日期进行测试: {current_date}")
    save_nph_stock_spot_data(current_date)
