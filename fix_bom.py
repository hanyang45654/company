import os
p = r'D:\PythonProject\公司项目\api\routers\query.py'
with open(p, 'rb') as f:
    data = f.read()
if data[:3] == b'\xef\xbb\xbf':
    data = data[3:]
    with open(p, 'wb') as f:
        f.write(data)
    print('BOM REMOVED!')
else:
    print('No BOM found')
