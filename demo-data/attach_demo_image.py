# -*- coding: utf-8 -*-
"""给演示物品挂上实物图"""
import subprocess

URL = 'https://aka.doubaocdn.com/s/YmyoAMChOQ'
sql = "UPDATE found_item SET images='[\"%s\"]' WHERE id=101; SELECT id,title,item_status,images FROM found_item WHERE id=101;" % URL

r = subprocess.run(['docker', 'exec', 'school-mysql', 'mysql', '-uroot', '-proot123456', '-N',
                    '--default-character-set=utf8mb4', '-e', 'USE school_lost_found; ' + sql],
                   capture_output=True, text=True, encoding='utf-8')
print((r.stdout or '').strip()[:200])
print('ERR:', (r.stderr or '').strip()[:120])
