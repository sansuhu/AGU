#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os.path
import sys
import random
from instock.lib.singleton_type import singleton_type

# 在项目运行时，临时将项目路径添加到环境变量
cpath_current = os.path.dirname(os.path.dirname(__file__))
cpath = os.path.abspath(os.path.join(cpath_current, os.pardir))
sys.path.append(cpath)
proxy_filename = os.path.join(cpath_current, 'config', 'proxy.txt')

__author__ = 'myh '
__date__ = '2025/1/6 '


# 读取代理
class proxys(metaclass=singleton_type):
    def __init__(self):
        self.data = None
        self.api_proxy = None
        self.use_api = True  # 默认使用API代理
        
        # 尝试从文件读取代理
        try:
            with open(proxy_filename, "r") as file:
                file_data = list(set(line.strip() for line in file.readlines() if line.strip()))
                if file_data:
                    self.data = file_data
                    self.use_api = False  # 如果有文件代理，优先使用文件代理
                    print(f"[代理系统] 从文件加载了 {len(file_data)} 个代理")
        except Exception:
            pass
        
        # 如果没有文件代理，使用智能代理管理器
        if self.use_api:
            try:
                from instock.core.smart_proxy_manager import SmartProxyManager
                self.api_proxy = SmartProxyManager()
                print("[代理系统] 使用智能代理管理器模式")
            except Exception as e:
                print(f"[代理系统] 智能代理管理器初始化失败: {str(e)}")
                self.use_api = False

    def get_data(self):
        return self.data

    def get_proxies(self):
        """获取代理IP，每次调用都会检查过期时间并自动更新"""
        # 优先使用智能代理管理器
        if self.use_api and self.api_proxy:
            proxy = self.api_proxy.get_proxy()
            if proxy:
                return proxy
        
        # 回退到文件代理
        if self.data is None or len(self.data) == 0:
            return None

        # 文件代理模式下，尝试获取有效代理
        max_attempts = min(5, len(self.data))  # 最多尝试5次或数据长度次
        for _ in range(max_attempts):
            proxy = random.choice(self.data)
            if self._validate_file_proxy(proxy):
                return {"http": proxy, "https": proxy}
            else:
                # 移除无效代理
                if proxy in self.data:
                    self.data.remove(proxy)
                    print(f"[代理系统] 移除无效代理: {proxy}")
        
        print("[代理系统] 所有文件代理都无效，返回None")
        return None
    
    def get_fresh_proxy(self):
        """获取新鲜的代理IP（强制获取新的）"""
        if self.use_api and self.api_proxy:
            # 强制更新智能代理
            return self.api_proxy.get_proxy(force_update=True)
        else:
            # 文件代理模式下随机选择
            return self.get_proxies()
    
    def get_proxy_info(self):
        """获取代理信息"""
        if self.use_api and self.api_proxy:
            return self.api_proxy.get_proxy_info()
        return None
    
    def force_update_proxy(self):
        """强制更新代理（仅智能代理模式有效）"""
        if self.use_api and self.api_proxy:
            return self.api_proxy.force_update()
        return False
    
    def _validate_file_proxy(self, proxy):
        """验证文件代理是否可用"""
        try:
            import requests
            test_url = "http://icanhazip.com"
            proxies = {
                'http': f'http://{proxy}',
                'https': f'http://{proxy}'
            }
            
            response = requests.get(test_url, proxies=proxies, timeout=5)
            return response.status_code == 200
        except Exception:
            return False


# 便捷函数，供其他模块使用
def get_proxy_for_request():
    """为请求获取代理IP，每次调用都会检查过期时间"""
    proxy_instance = proxys()
    return proxy_instance.get_proxies()


def get_fresh_proxy_for_request():
    """为请求获取新鲜的代理IP（强制获取新的）"""
    proxy_instance = proxys()
    return proxy_instance.get_fresh_proxy()


def get_proxy_info():
    """获取当前代理的详细信息"""
    proxy_instance = proxys()
    return proxy_instance.get_proxy_info()

"""
    def get_proxies(self):
        if self.data is None:
            return None

        while len(self.data) > 0:
            proxy = random.choice(self.data)
            if https_validator(proxy):
                return {"http": proxy, "https": proxy}
            self.data.remove(proxy)

        return None


from requests import head
def https_validator(proxy):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; WOW64; rv:34.0) Gecko/20100101 Firefox/34.0',
               'Accept': '*/*',
               'Connection': 'keep-alive',
               'Accept-Language': 'zh-CN,zh;q=0.8'}
    proxies = {"http": f"{proxy}", "https": f"{proxy}"}
    try:
        r = head("https://data.eastmoney.com", headers=headers, proxies=proxies, timeout=3, verify=False)
        return True if r.status_code == 200 else False
    except Exception as e:
        return False
"""