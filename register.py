#!/usr/bin/python3.12
# -*- coding: utf-8 -*-
#
# @Time  : 2026/8/20 16:36
# @File  : register.py

from datetime import datetime
import time
from pathlib import Path
from threading import Lock

import yaml
from DrissionPage import Chromium, ChromiumOptions
from loguru import logger

from bit import BitPlus
from mails import get_email_provider

with open('cfg.yaml', 'r', encoding='utf-8') as file:
    cfg = yaml.load(file, Loader=yaml.FullLoader)
write_lock = Lock()

co = ChromiumOptions().auto_port()
co.incognito()  # 匿名模式
email_provider = get_email_provider()


class Register(object):

    def __init__(self):

        self.api_key = None
        self.send_datetime = None
        proxy_config = dict()
        if cfg['use_proxy']:
            proxy_config = {
                'proxyMethod': 3,
                'proxyType': 'http',
                'dynamicIpUrl': f'http://127.0.0.1:{cfg["proxy_backend_port"]}/get-proxy',
            }
        profile_id, profile = BitPlus.create_profile(proxy_config=proxy_config)
        self.bit = BitPlus(profile_id)
        self.bit.open()
        browser = Chromium(self.bit.open_data['http'])
        self.tab = browser.latest_tab

        self.email = email_provider.get_email()

    def get_api_key(self):
        self.tab('tx:Create API Key', timeout=cfg['timeout']).click()
        self.tab('#api-key-name').input('Production Backend')
        self.tab.wait(0.5)
        self.tab('@type=submit').click()
        self.tab.wait(1)
        for ele in self.tab.eles('tx^rqsty-sk-'):
            ak = ele.text
            if ' ' not in ak:
                self.api_key = ak
                logger.info(f'获取到 api_key={self.api_key}')
                return
        raise Exception('没有获取到合法的 ak')

    def verify_opt(self):
        code = email_provider.get_mail(
            self.email,
            self.send_datetime
        )['code_match']
        logger.info(f'收到验证码 | code={code}')
        self.tab('@data-feedback=info').input(code)
        self.tab.wait(10)

    def pass_cf(self):
        start = time.time()
        idx = 0
        while True:
            idx += 1
            logger.debug(f'开始第 {idx} 次通过 cf...')
            if 'Verify your email' in self.tab.html:
                logger.info('已通过 cf 盾')
                return
            if 'The CAPTCHA failed to load. ' in self.tab.html:
                raise Exception('The CAPTCHA failed to load. ')
            if time.time() - start > cfg['timeout']:
                raise TimeoutError('通过 cf 盾超时')
            try:
                ele = self.tab.ele('#clerk-captcha', timeout=5)
                if ele:
                    width, height = ele.rect.size
                    self.tab.actions.move_to(ele, offset_x=int(width / 20), offset_y=int(height / 2)).click()
                    self.tab.wait(3)
            except Exception as e:
                logger.warning(f'尝试通过 cf 盾报错 开始下一次尝试 | e={e}')

    def sign_in(self):
        for i in range(3):
            self.tab.get('https://console.aihubmix.com/sign-in')
            self.tab.wait(1)
            if self.tab('#identifier-field', timeout=5):
                break
        self.tab('#identifier-field').input(self.email)
        self.tab('tx:Continue').click()
        self.tab('#password-field').input(self.email.split('@')[0])
        self.tab('tx:Continue').click()
        self.tab.wait(3)

    def run(self):
        self.tab.get('https://app.requesty.ai/sign-up')
        self.tab.wait.doc_loaded()

        self.send_datetime = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.tab('#emailAddress-field').input(self.email)
        self.tab('#password-field').input(self.email.split('@')[0])
        # 保险起见多选几次
        self.tab('@name=legalAccepted').check()
        self.tab('@name=legalAccepted').check()
        self.tab('@name=legalAccepted').check()
        self.tab('@name=legalAccepted').check()
        self.tab('tx:Continue').click()

        self.pass_cf()
        self.verify_opt()
        self.get_api_key()

        with write_lock:
            Path('data.txt').open('a', encoding='utf-8').write(
                f"{self.email}----{self.email.split('@')[0]}----{self.api_key}\n"
            )
        logger.success('注册成功')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            self.bit.close()
        except:
            logger.warning('关闭浏览器失败')
        try:
            self.bit.delete()
        except:
            logger.warning('删除浏览器失败')


if __name__ == '__main__':
    with Register() as register:
        register.run()
