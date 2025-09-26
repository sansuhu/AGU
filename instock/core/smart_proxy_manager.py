#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os.path
import sys
import time
import threading
import requests
import json
from datetime import datetime, timedelta
from instock.lib.singleton_type import singleton_type

# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)

# 配置文件路径
proxy_config_file = os.path.join(cpath_current, 'config', 'proxy_config.json')

__author__ = 'chenyang'
__date__ = '2025/1/6'


class SmartProxyManager(metaclass=singleton_type):
    """智能代理IP管理器 - 优化IP资源使用"""
    
    def __init__(self):
        # 从配置文件加载配置
        self.config = self._load_config()
        
        self.api_key = self.config.get('api_key', 'QBP0AXMR')
        self.api_url = self.config.get('api_url', 'https://share.proxy.qg.net/get')
        self.current_proxy = None
        self.proxy_expire_time = None
        self.proxy_lifetime = self.config.get('proxy_lifetime', 60)  # 代理IP生命周期
        self.lock = threading.Lock()
        self.api_failed_count = 0
        self.max_failures = self.config.get('max_failures', 3)
        self.consecutive_failures = 0  # 连续失败次数
        self.max_consecutive_failures = self.config.get('max_consecutive_failures', 5)  # 最大连续失败次数
        self.last_request_time = None  # 上次请求时间
        self.request_count = 0  # 当前IP的请求次数
        self.max_requests_per_ip = self.config.get('max_requests_per_ip', 50)  # 每个IP最大请求次数
        
        # 加载已更新的股票状态
        self.updated_stocks = self._load_updated_stocks()
        
        # 立即获取第一个代理
        self._update_proxy()
    
    def _load_config(self):
        """加载代理配置文件"""
        try:
            if os.path.exists(proxy_config_file):
                with open(proxy_config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    print(f"[智能代理] 成功加载配置文件: {proxy_config_file}")
                    return config
            else:
                print(f"[智能代理] 配置文件不存在: {proxy_config_file}，使用默认配置")
        except Exception as e:
            print(f"[智能代理] 加载配置文件失败: {str(e)}，使用默认配置")
        
        # 返回默认配置
        return {
            'api_key': 'QBP0AXMR',
            'api_url': 'https://share.proxy.qg.net/get',
            'proxy_lifetime': 60,
            'max_requests_per_ip': 50,
            'max_consecutive_failures': 5,
            'max_failures': 3
        }
    
    def _load_updated_stocks(self):
        """加载已更新的股票状态"""
        try:
            json_file = os.path.join(cpath_current, 'log', 'stock_update_status.json')
            if os.path.exists(json_file):
                with open(json_file, 'r', encoding='utf-8') as f:
                    status_data = json.load(f)
                    # 提取成功更新和跳过的股票代码（都应该被认为是已更新）
                    updated_stocks = set()
                    for symbol, info in status_data.get('stocks', {}).items():
                        status = info.get('status')
                        if status in ['success', 'skipped']:
                            updated_stocks.add(symbol)
                    print(f"[智能代理] 加载了 {len(updated_stocks)} 只已更新的股票（包含成功和跳过）")
                    return updated_stocks
        except Exception as e:
            print(f"[智能代理] 加载已更新股票状态失败: {str(e)}")
        return set()
    
    def is_stock_updated(self, symbol):
        """检查股票是否已经更新过"""
        return symbol in self.updated_stocks
    
    def mark_stock_updated(self, symbol):
        """标记股票为已更新"""
        self.updated_stocks.add(symbol)
    
    def get_failed_stocks(self):
        """获取需要重新处理的失败股票列表"""
        try:
            json_file = os.path.join(cpath_current, 'log', 'stock_update_status.json')
            if os.path.exists(json_file):
                with open(json_file, 'r', encoding='utf-8') as f:
                    status_data = json.load(f)
                    # 提取失败的股票代码
                    failed_stocks = []
                    for symbol, info in status_data.get('stocks', {}).items():
                        if info.get('status') == 'failed':
                            failed_stocks.append({
                                'symbol': symbol,
                                'name': info.get('name', symbol),
                                'message': info.get('message', ''),
                                'data_count': info.get('data_count', 0)
                            })
                    print(f"[智能代理] 发现 {len(failed_stocks)} 只失败的股票需要重新处理")
                    return failed_stocks
        except Exception as e:
            print(f"[智能代理] 读取失败股票状态失败: {str(e)}")
        return []
    
    def is_stock_failed(self, symbol):
        """检查股票是否处于失败状态"""
        try:
            json_file = os.path.join(cpath_current, 'log', 'stock_update_status.json')
            if os.path.exists(json_file):
                with open(json_file, 'r', encoding='utf-8') as f:
                    status_data = json.load(f)
                    stock_info = status_data.get('stocks', {}).get(symbol, {})
                    return stock_info.get('status') == 'failed'
        except Exception as e:
            print(f"[智能代理] 检查股票失败状态失败: {str(e)}")
        return False
    
    def _update_proxy(self):
        """从API获取新的代理IP"""
        try:
            params = {
                'key': self.api_key,
                'num': 1,
                'distinct': True,
                'isp': 0,
            }
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Connection': 'keep-alive'
            }
            
            print(f"[智能代理] 正在请求新代理: {self.api_url}?key={self.api_key}&num=1&distinct=True&isp=0")
            
            response = requests.get(self.api_url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 400:
                print(f"[智能代理] 400错误 - 请求参数可能有问题")
                print(f"[智能代理] 响应内容: {response.text}")
                return False
            
            response.raise_for_status()
            data = response.json()
            
            if data.get('code') == 'SUCCESS' and data.get('data'):
                proxy_info = data['data'][0]
                server = proxy_info.get('server')
                proxy_ip = proxy_info.get('proxy_ip')
                area = proxy_info.get('area', '未知')
                isp = proxy_info.get('isp', '未知')
                deadline = proxy_info.get('deadline', '未知')
                
                if server:
                    # 验证代理是否可用
                    if self._validate_proxy(server):
                        self.current_proxy = {
                            'server': server,
                            'proxy_ip': proxy_ip,
                            'area': area,
                            'isp': isp,
                            'deadline': deadline,
                            'proxies_dict': {
                                'http': f'http://{server}',
                                'https': f'http://{server}'
                            }
                        }
                        # 设置过期时间
                        self.proxy_expire_time = datetime.now() + timedelta(seconds=self.proxy_lifetime)
                        self.request_count = 0  # 重置请求计数
                        self.consecutive_failures = 0  # 重置连续失败计数
                        
                        print(f"[智能代理] 成功获取新代理: {server} ({area} {isp}) 过期时间: {self.proxy_expire_time.strftime('%H:%M:%S')}")
                        self.api_failed_count = 0
                        return True
                    else:
                        print(f"[智能代理] 代理 {server} 验证失败，尝试获取下一个")
                        self.api_failed_count += 1
                        return False
            else:
                print(f"[智能代理] 获取代理失败: {data.get('code', 'UNKNOWN')} - {data}")
                
        except requests.exceptions.HTTPError as e:
            self.api_failed_count += 1
            print(f"[智能代理] HTTP错误: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[智能代理] 错误响应内容: {e.response.text}")
                
        except requests.exceptions.RequestException as e:
            self.api_failed_count += 1
            print(f"[智能代理] 请求异常: {str(e)}")
        except Exception as e:
            self.api_failed_count += 1
            print(f"[智能代理] 其他异常: {str(e)}")
        
        return False
    
    def _validate_proxy(self, proxy_server):
        """验证代理是否可用"""
        try:
            test_urls = [
      
                "http://ipinfo.io/ip"
            ]
            
            proxies = {
                'http': f'http://{proxy_server}',
                'https': f'http://{proxy_server}'
            }
            
            print(f"[代理验证] 正在验证代理: {proxy_server}")
            
            for test_url in test_urls:
                try:
                    response = requests.get(test_url, proxies=proxies, timeout=10)
                    if response.status_code == 200:
                        print(f"[代理验证] 代理 {proxy_server} 验证成功 (使用 {test_url})")
                        return True
                    else:
                        print(f"[代理验证] 代理 {proxy_server} 验证失败，状态码: {response.status_code} (使用 {test_url})")
                        
                except Exception as url_e:
                    print(f"[代理验证] 代理 {proxy_server} 验证异常 (使用 {test_url}): {str(url_e)}")
                    continue
            
            print(f"[代理验证] 代理 {proxy_server} 所有测试URL都失败")
            return False
                
        except Exception as e:
            print(f"[代理验证] 代理 {proxy_server} 验证异常: {str(e)}")
            return False
    
    def _is_proxy_expired(self):
        """检查代理是否已过期"""
        if self.current_proxy is None or self.proxy_expire_time is None:
            return True
        return datetime.now() >= self.proxy_expire_time
    
    def _should_update_proxy(self):
        """判断是否应该更新代理"""
        # 代理过期
        if self._is_proxy_expired():
            print(f"[智能代理] 代理已过期，需要更新")
            return True
        
        # 请求次数过多
        if self.request_count >= self.max_requests_per_ip:
            print(f"[智能代理] 当前IP请求次数已达上限 {self.max_requests_per_ip}，需要更新")
            return True
        
        # 连续失败次数过多
        if self.consecutive_failures >= self.max_consecutive_failures:
            print(f"[智能代理] 连续失败次数过多 {self.consecutive_failures}，需要更新代理")
            return True
        
        return False
    
    def get_proxy(self, force_update=False):
        """获取当前可用的代理，智能决定是否更新"""
        with self.lock:
            # 强制更新
            if force_update:
                print(f"[智能代理] 强制更新代理")
                self._update_proxy()
            # 检查是否需要更新
            elif self._should_update_proxy():
                print(f"[智能代理] 需要更新代理")
                self._update_proxy()
            
            if self.current_proxy and not self._is_proxy_expired():
                return self.current_proxy['proxies_dict']
            else:
                print("[智能代理] 无法获取有效代理")
                return None
    
    def record_request_success(self):
        """记录请求成功"""
        self.consecutive_failures = 0
        self.request_count += 1
        self.last_request_time = datetime.now()
        print(f"[智能代理] 请求成功，当前IP请求次数: {self.request_count}")
    
    def record_request_failure(self, error_str=""):
        """记录请求失败"""
        self.consecutive_failures += 1
        print(f"[智能代理] 请求失败，连续失败次数: {self.consecutive_failures}")
        
        # 检查是否是严重错误，需要立即更换代理
        serious_errors = [
            '429', 'too many requests', 'forbidden', 'blocked',
            'proxy', 'connection', 'timeout', 'refused'
        ]
        
        is_serious_error = any(keyword in error_str.lower() for keyword in serious_errors)
        if is_serious_error:
            print(f"[智能代理] 检测到严重错误，立即更新代理")
            self._update_proxy()
    
    def record_empty_data(self):
        """记录获取到空数据的情况，这通常表示IP被限制"""
        self.consecutive_failures += 1
        print(f"[智能代理] 获取到空数据，可能IP被限制，连续失败次数: {self.consecutive_failures}")
        
        # 空数据通常表示IP被限制，立即更换代理
        print(f"[智能代理] 检测到空数据，立即更新代理")
        self._update_proxy()
    
    def get_proxy_info(self):
        """获取当前代理的详细信息"""
        with self.lock:
            if self.current_proxy:
                is_expired = self._is_proxy_expired()
                return {
                    'server': self.current_proxy['server'],
                    'proxy_ip': self.current_proxy['proxy_ip'],
                    'area': self.current_proxy['area'],
                    'isp': self.current_proxy['isp'],
                    'deadline': self.current_proxy['deadline'],
                    'expire_time': self.proxy_expire_time.strftime('%Y-%m-%d %H:%M:%S') if self.proxy_expire_time else '未知',
                    'is_expired': is_expired,
                    'remaining_seconds': max(0, int((self.proxy_expire_time - datetime.now()).total_seconds())) if self.proxy_expire_time and not is_expired else 0,
                    'request_count': self.request_count,
                    'consecutive_failures': self.consecutive_failures
                }
            return None
    
    def force_update(self):
        """强制更新代理"""
        with self.lock:
            return self._update_proxy()
    
    def is_proxy_available(self):
        """检查代理是否可用"""
        return self.current_proxy is not None and not self._is_proxy_expired()
    
    def reload_config(self):
        """重新加载配置文件"""
        with self.lock:
            old_config = self.config.copy()
            self.config = self._load_config()
            
            # 更新配置值
            self.api_key = self.config.get('api_key', 'QBP0AXMR')
            self.api_url = self.config.get('api_url', 'https://share.proxy.qg.net/get')
            self.proxy_lifetime = self.config.get('proxy_lifetime', 60)
            self.max_failures = self.config.get('max_failures', 3)
            self.max_consecutive_failures = self.config.get('max_consecutive_failures', 5)
            self.max_requests_per_ip = self.config.get('max_requests_per_ip', 50)
            
            # 如果API key发生变化，强制更新代理
            if old_config.get('api_key') != self.api_key:
                print(f"[智能代理] API key已更新，强制更新代理")
                self._update_proxy()
            
            print(f"[智能代理] 配置已重新加载")
            return True


# 为了保持与原有代码的兼容性，提供简单的接口
def get_smart_proxy_manager():
    """获取智能代理管理器实例"""
    return SmartProxyManager()


def get_smart_proxy():
    """获取智能代理，复用现有IP"""
    manager = SmartProxyManager()
    return manager.get_proxy()


def get_fresh_smart_proxy():
    """获取新的智能代理（强制更新）"""
    manager = SmartProxyManager()
    return manager.get_proxy(force_update=True)


def get_smart_proxy_info():
    """获取智能代理的详细信息"""
    manager = SmartProxyManager()
    return manager.get_proxy_info()


def reload_smart_proxy_config():
    """重新加载智能代理配置"""
    manager = SmartProxyManager()
    return manager.reload_config()


if __name__ == "__main__":
    # 测试代码
    print("测试智能代理管理器...")
    
    manager = SmartProxyManager()
    
    # 等待一下让代理获取完成
    time.sleep(1)
    
    # 获取代理
    proxy = manager.get_proxy()
    print(f"获取到的代理: {proxy}")
    
    # 获取代理信息
    info = manager.get_proxy_info()
    print(f"代理详细信息: {info}")
    
    # 测试使用代理进行请求
    if proxy:
        try:
            test_url = "http://httpbin.org/ip"
            response = requests.get(test_url, proxies=proxy, timeout=10)
            print(f"使用代理请求测试: {response.json()}")
            manager.record_request_success()
        except Exception as e:
            print(f"代理请求测试失败: {str(e)}")
            manager.record_request_failure(str(e))
    
    # 测试IP复用
    print("测试IP复用...")
    for i in range(5):
        proxy2 = manager.get_proxy()
        print(f"第{i+1}次获取代理: {proxy2}")
        time.sleep(1)
    
    # 测试强制更新
    print("测试强制更新...")
    proxy3 = manager.get_proxy(force_update=True)
    print(f"强制更新后的代理: {proxy3}")
