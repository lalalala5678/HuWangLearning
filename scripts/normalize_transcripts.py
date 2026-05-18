from __future__ import annotations

import json
import re
import time
from pathlib import Path

from opencc import OpenCC


OUTPUT_ROOT = Path("transcripts")
OPENCC = OpenCC("t2s")

REPLACEMENTS: list[tuple[str, str]] = [
    # Final human QA pass: high-confidence ASR fixes seen in the 20 AI-ready files.
    ("WARB修", "WebShell"),
    ("Web修", "WebShell"),
    ("WAPSIO", "WebShell"),
    ("WARBOFLUX", "WebFlux"),
    ("WARBOFUX", "WebFlux"),
    ("WARBO FHG", "WebFlux"),
    ("WARBO", "Web"),
    ("WARB", "Web"),
    ("WABB", "Web"),
    ("WABO", "Web"),
    ("WAB", "Web"),
    ("WAP程序", "Web程序"),
    ("WAP应用", "Web应用"),
    ("WAP测试", "Web测试"),
    ("WAP日志", "Web日志"),
    ("WAP上面", "Web上面"),
    ("WAP的", "Web的"),
    ("WAP里面", "Web里面"),
    ("WAP", "Web"),
    ("Burple shooter", "Burp Suite"),
    ("BUB速度", "Burp Suite"),
    ("bub速度", "Burp Suite"),
    ("BUB数的", "Burp Suite"),
    ("bub数的", "Burp Suite"),
    ("BUB呢", "Burp Suite呢"),
    ("bub呢", "Burp Suite呢"),
    ("bub手统", "Burp Suite"),
    ("bub手", "Burp Suite"),
    ("八部数", "Burp Suite"),
    ("抓包不数", "Burp Suite"),
    ("buff书台", "Burp Suite"),
    ("buff书", "Burp Suite"),
    ("报复数字", "Burp Suite"),
    ("BUB", "Burp Suite"),
    ("bub", "Burp Suite"),
    ("Burpshuter", "Burp Suite"),
    ("Burpshut", "Burp Suite"),
    ("BurpShut", "Burp Suite"),
    ("WiShake", "Wireshark"),
    ("WiShark", "Wireshark"),
    ("PROXIFR", "Proxifier"),
    ("PROXIFIER", "Proxifier"),
    ("HP和HPS", "HTTP和HTTPS"),
    ("HTTP和HPS", "HTTP和HTTPS"),
    ("HP或HPS", "HTTP或HTTPS"),
    ("HTTP或HPS", "HTTP或HTTPS"),
    ("HPSHPS", "HTTPS"),
    ("HPS4S", "HTTPS"),
    ("基于HPS对吧S这种", "基于HTTPS这种"),
    ("基于HP", "基于HTTPS"),
    ("基于HPS", "基于HTTPS"),
    ("HPS对吧", "HTTPS"),
    ("S对吧", ""),
    ("S这种", "这种"),
    ("对吧S这种", "这种"),
    ("HPS对吧S", "HTTPS"),
    ("G13和G13S", "JA3和JA3S"),
    ("G13S", "JA3S"),
    ("G13", "JA3"),
    ("J3和J3S", "JA3和JA3S"),
    ("J3S", "JA3S"),
    ("J3", "JA3"),
    ("上限协议", "上线协议"),
    ("上限", "上线"),
    ("内存嘛", "内存马"),
    ("类似码", "内存马"),
    ("类似马", "内存马"),
    ("webshow", "WebShell"),
    ("webShow", "WebShell"),
    ("webl内存马", "Web内存马"),
    ("web内存马", "Web内存马"),
    ("RootKid", "Rootkit"),
    ("Rootkey", "Rootkit"),
    ("rootkey", "Rootkit"),
    ("root key", "Rootkit"),
    ("Ruki", "Rootkit"),
    ("CR号门", "C2后门"),
    ("CR后门", "C2后门"),
    ("CR软件", "C2软件"),
    ("cl后门", "C2后门"),
    ("cl通讯", "C2通讯"),
    ("Sale后门", "Shell后门"),
    ("share后门", "Shell后门"),
    ("home门", "后门"),
    ("定心", "定性"),
    ("商界课程", "上节课程"),
    ("商界课", "上节课"),
    ("商气的", "上节的"),
    ("商气内容", "上节内容"),
    ("商气", "上节"),
    ("商界科", "上节课"),
    ("商商界", "上节课"),
    ("商全上去", "上传上去"),
    ("热素病毒", "勒索病毒"),
    ("热素软件", "勒索软件"),
    ("热素民毒", "勒索病毒"),
    ("热索病毒", "勒索病毒"),
    ("热索民毒", "勒索病毒"),
    ("热索软件", "勒索软件"),
    ("热索的", "勒索的"),
    ("那时候病毒", "勒索病毒"),
    ("那所病毒", "勒索病毒"),
    ("烙素病毒", "勒索病毒"),
    ("包泼", "爆破"),
    ("包拨", "爆破"),
    ("报复世界", "爆破事件"),
    ("鬼隧道", "代理隧道"),
    ("精尘", "进程"),
    ("精源", "进程"),
    ("进成", "进程"),
    ("日式", "日志"),
    ("日资", "日志"),
    ("SMP协议", "ICMP协议"),
    ("SMP数据包", "ICMP数据包"),
    ("SMP的行为", "ICMP的行为"),
    ("SMP的流量", "ICMP的流量"),
    ("SMP爆", "ICMP包"),
    ("真正表达师", "正则表达式"),
    ("真正表达斯", "正则表达式"),
    ("真正表达式", "正则表达式"),
    ("真正表达", "正则表达"),
    ("正在表达斯", "正则表达式"),
    ("真折枯", "正则库"),
    ("规则枯", "规则库"),
    ("算法的内心", "算法的核心"),
    ("文件内心", "文件类型"),
    ("Web的内心", "Web的类型"),
    ("Waffle", "WAF"),
    ("HPS的", "HTTPS的"),
    ("HPS呢", "HTTPS呢"),
    ("HPS协议", "HTTPS协议"),
    ("HPS网站", "HTTPS网站"),
    ("HPS包", "HTTPS包"),
    ("HPS上", "HTTPS上"),
    ("HPS", "HTTPS"),
    ("HP1的", "HTTP的"),
    ("HP的", "HTTP的"),
    ("HP呢", "HTTP呢"),
    ("HP包", "HTTP包"),
    ("HP协议", "HTTP协议"),
    ("HP和", "HTTP和"),
    ("非HP", "非HTTP"),
    ("APS", "HTTPS"),
    ("ADP", "HTTP"),
    ("HDP", "HTTP"),
    ("HTP", "HTTP"),
    ("AP上限", "HTTP上线"),
    ("AP上线", "HTTP上线"),
    ("AP的", "HTTP的"),
    ("AP呢", "HTTP呢"),
    ("AP包", "HTTP包"),
    ("AP协议", "HTTP协议"),
    ("非AP", "非HTTP"),
    ("抓AP", "抓HTTP"),
    ("用AP", "用HTTP"),
    ("增数消炎", "证书校验"),
    ("增数", "证书"),
    ("代Y代理", "代理"),
    ("代Y", "代理"),
    ("微秀工具", "WebShell工具"),
    ("名领", "命令"),
    ("命领", "命令"),
    ("执行命运", "执行命令"),
    ("其他图形打进来", "其他途径打进来"),
    ("其他图形来测试", "其他途径来测试"),
    ("修除了", "去除了"),
    ("保持一支点击", "保持一致,点击"),
    ("保持一支", "保持一致"),
    ("一支点击", "一致,点击"),
    ("127008080", "127.0.0.1:8080"),
    ("127001", "127.0.0.1"),
    ("12701", "127.0.0.1"),
    ("茶杯", "Charles"),
    ("查背", "Charles"),
    ("查别", "Charles"),
    ("查杯", "Charles"),
    ("查被", "Charles"),
    ("咱呗", "Charles"),
    ("FIDELER", "Fiddler"),
    ("FIDEL", "Fiddler"),
    ("FIDER", "Fiddler"),
    ("FID对", "Fiddler"),
    ("file的", "Fiddler的"),
    ("克莱", "科来"),
    ("柯来", "科来"),
    ("克兰", "科来"),
    ("客乃", "科来"),
    ("客莱", "科来"),
    ("封包大侠", "封包工具"),
    ("风暴大侠", "封包工具"),
    ("风暴技术", "封包技术"),
    ("风暴工具", "封包工具"),
    ("用风暴", "用封包工具"),
    ("直接抓风暴", "直接抓封包"),
    ("风暴抓", "封包抓"),
    ("风暴", "封包"),
    ("帧数文件", "证书文件"),
    ("帧数问题", "证书问题"),
    ("帧数没", "证书没"),
    ("帧数要", "证书要"),
    ("帧数的", "证书的"),
    ("帧数", "证书"),
    ("真数没", "证书没"),
    ("真数呢", "证书呢"),
    ("真数的", "证书的"),
    ("真数", "证书"),
    ("软理", "原理"),
    ("软硬", "原理"),
    ("软音", "原理"),
    ("反变译", "反编译"),
    ("不可离乡的算法", "不可逆的算法"),
    ("不可离的算法", "不可逆的算法"),
    ("不可离的一个勒索病毒", "不可解的一个勒索病毒"),
    ("不可离", "不可逆"),
    ("可离箱", "可解"),
    ("可离的", "可解的"),
    ("可离了", "可解了"),
    ("离箱", "逆向"),
    ("立香", "逆向"),
    ("反离箱", "反逆向"),
    ("防离箱", "防逆向"),
    ("热瘦病毒", "勒索病毒"),
    ("热酬病毒", "勒索病毒"),
    ("热水病毒", "勒索病毒"),
    ("热水", "勒索"),
    ("恶索病毒", "勒索病毒"),
    ("网口病毒", "挖矿病毒"),
    ("挖框", "挖矿"),
    ("瓦矿", "挖矿"),
    ("冰毒", "病毒"),
    ("蓝堆", "蓝队"),
    ("难对", "蓝队"),
    ("难队", "蓝队"),
    ("男队", "蓝队"),
    ("红对", "红队"),
    ("加瓦", "Java"),
    ("PP程序", "PHP程序"),
    ("PP的源码", "PHP的源码"),
    ("PP和Java", "PHP和Java"),
    ("PEP和Jb", "PHP和Java"),
    ("软声开发", "原生开发"),
    ("软生开发", "原生开发"),
    ("原生态", "原生"),
    ("ATM代码", "HTML代码"),
    ("ATM页面", "HTML页面"),
    ("ATM文件", "HTML文件"),
    ("ATM5", "HTML5"),
    ("H5ATM5", "H5/HTML5"),
    ("ATM就是我们说的H5", "HTML就是我们说的H5"),
    ("ATM是HTML5", "HTML是HTML5"),
    ("测�能理解吗", "测试,能理解吗"),
    ("其他测�", "其他测试"),
    ("不可逆箱", "不可逆"),
    ("可逆箱的", "可解的"),
    ("二进一箱", "二进制逆向"),
    ("二进日立箱", "二进制逆向"),
    ("二进知", "二进制"),
    ("安卓利箱", "安卓逆向"),
    ("小利箱", "小逆向"),
    ("反利箱", "反逆向"),
    ("防利箱", "防逆向"),
    ("利箱", "逆向"),
    ("立箱", "逆向"),
    ("逆箱", "逆向"),
    ("一箱", "逆向"),
    ("理想知识点", "逆向知识点"),
    ("APP的理想", "APP的逆向"),
    ("搞APP理想", "搞APP逆向"),
    ("酸法的理想", "算法的逆向"),
    ("理想解密", "逆向解密"),
    ("被理想破解", "被逆向破解"),
    ("可离那个文本", "加密的文本"),
    ("热熟病毒", "勒索病毒"),
    ("酸法利箱", "算法逆向"),
    ("酸法", "算法"),
    ("DXAXRSA", "DES、AES、RSA"),
    ("AS加密", "AES加密"),
    ("AS之后", "AES之后"),
    ("k便宜量", "Key偏移量"),
    ("K偏一粮", "Key偏移量"),
    ("偏意量", "偏移量"),
    ("便宜量", "偏移量"),
    ("密思", "密钥"),
    ("迷吻", "密文"),
    ("谜文", "密文"),
    ("渔民", "域名"),
    ("IPT字", "IP地址"),
    ("IPD值", "IP地址"),
    ("IPT", "IP地址"),
    ("IPD", "IP地址"),
    ("档口", "端口"),
    ("短口", "端口"),
    ("加估", "加固"),
    ("夹壳", "加壳"),
    ("lilux", "Linux"),
    ("Lilux", "Linux"),
    ("TOMCARD", "Tomcat"),
    ("TOMCUT", "Tomcat"),
    ("支点", "知识点"),
    ("ATP和ATPS", "HTTP和HTTPS"),
    ("ATP 和 ATPS", "HTTP 和 HTTPS"),
    ("ATPS", "HTTPS"),
    ("ATP包", "HTTP包"),
    ("ATP协议", "HTTP协议"),
    ("ATP请求", "HTTP请求"),
    ("ATP响应", "HTTP响应"),
    ("ATP数据", "HTTP数据"),
    ("ATP的", "HTTP的"),
    ("bubsuit", "Burp Suite"),
    ("bubsuite", "Burp Suite"),
    ("BubSuite", "Burp Suite"),
    ("bup suite", "Burp Suite"),
    ("burp suite", "Burp Suite"),
    ("抓捕工具", "抓包工具"),
    ("抓捕技术", "抓包技术"),
    ("抓捕数据", "抓包数据"),
    ("抓捕的话", "抓包的话"),
    ("抓捕呢", "抓包呢"),
    ("真吻", "正文"),
    ("真文", "正文"),
    ("反回头", "返回头"),
    ("反回回来的", "返回回来的"),
    ("反回", "返回"),
    ("流浪器", "浏览器"),
    ("生态元素", "审查元素"),
    ("拦记", "拦截"),
    ("低子", "地址"),
    ("拥户", "用户"),
    ("信求", "请求"),
    ("商权文件", "上传文件"),
    ("商场文件", "上传文件"),
    ("书的密码", "输的密码"),
    ("ua头", "UA头"),
    ("cooking", "Cookie"),
    ("request hot", "request header"),
    ("request head", "request header"),
    ("response hands", "response headers"),
    ("openchains", "OPTIONS"),
    ("open chain", "OPTIONS"),
    ("hand啊put啊", "HEAD、PUT"),
    ("delete啊OPTIONS啊connect", "DELETE、OPTIONS、CONNECT"),
    ("Web Shell", "WebShell"),
    ("web shell", "WebShell"),
    ("webshell", "WebShell"),
    ("Post Man", "Postman"),
    ("post man", "Postman"),
    ("Root Kit", "Rootkit"),
    ("root kit", "Rootkit"),
    ("ADP协议", "HTTP协议"),
    ("HGP协议", "HTTP协议"),
    ("HGP的", "HTTP的"),
    ("HGP数据", "HTTP数据"),
    ("HGP上", "HTTP上"),
    ("HTDP", "HTTP"),
    ("HBS", "HTTPS"),
    ("WAPSHOW工具", "WebShell工具"),
    ("WAPSHOW", "WebShell"),
    ("WAP端", "Web端"),
    ("Web修工具", "WebShell工具"),
    ("web show", "WebShell"),
    ("webq工具", "WebShell工具"),
    ("我不修工具", "WebShell工具"),
    ("我不学工具", "WebShell工具"),
    ("不修工具", "WebShell工具"),
    ("格斯拉", "哥斯拉"),
    ("冰鞋", "冰蝎"),
    ("REGORG", "reGeorg"),
    ("REGEORG", "reGeorg"),
    ("PTTS", "pTTS"),
    ("FRPRNPS", "FRP、NPS"),
    ("NPS啊", "NPS啊"),
    ("Rookit", "Rootkit"),
    ("RooKit", "Rootkit"),
    ("Rookie", "Rootkit"),
    ("TOMACATTOMACAT", "Tomcat"),
    ("TOMACAT", "Tomcat"),
    ("TOMCAD", "Tomcat"),
    ("TOMACART", "Tomcat"),
    ("TOMCADLocal", "Tomcat local"),
    ("WA包", "WAR包"),
    ("GSP后门", "JSP后门"),
    ("GSP的", "JSP的"),
    ("点GSP", ".jsp"),
    ("GSP", "JSP"),
    ("点ATM", ".asmx"),
    ("GA3S", "JA3S"),
    ("GA3", "JA3"),
    ("J13S", "JA3S"),
    ("J13", "JA3"),
    ("CJ13", "JA3"),
    ("JSJS", "eve.json"),
    ("SURCATA", "Suricata"),
    ("s-u-r-c-a-t-a", "Suricata"),
    ("smart x", "Snort"),
    ("K-bar", "Kibana"),
    ("Wobble", "Web"),
    ("YK的访问", "ELK的访问"),
    ("Dort", "Docker"),
    ("VTE", "VT"),
    ("YAML规则", "Yara规则"),
    ("YAML里面", "Yara里面"),
    ("内存码", "内存马"),
    ("商权漏洞", "上传漏洞"),
    ("商权文件", "上传文件"),
    ("商权后门", "上传后门"),
    ("商权攻击", "上传攻击"),
    ("商权上去", "上传上去"),
    ("商权上来", "上传上来"),
    ("商权的", "上传的"),
    ("商权过", "上传过"),
    ("商权", "上传"),
    ("AXSK", "AK/SK"),
    ("AXS", "AK/SK"),
    ("阿里文", "阿里云"),
    ("OSI资源", "OSS资源"),
    ("OS资源", "OSS资源"),
    ("OS点", "OSS点"),
    ("移点SP", "1.jsp"),
    ("疑点SP", "1.jsp"),
    ("点SP", ".jsp"),
    ("真相代理", "正向代理"),
    ("真相带领", "正向代理"),
    ("反向带领", "反向代理"),
    ("带领", "代理"),
    ("挑转流量", "跳转流量"),
    ("打减", "搭建"),
    ("打件", "搭建"),
    ("答件", "搭建"),
    ("软码", "源码"),
    ("原码", "源码"),
    ("圆码", "源码"),
    ("浮现", "复现"),
    ("辅现", "复现"),
    ("魔改", "魔改"),
    ("摩改", "魔改"),
    ("红堆", "红队"),
    ("查杀网站", "查杀网站"),
    ("低端扫", "D盾扫"),
    ("目楼", "目录"),
    ("后锥", "后缀"),
    ("后追", "后缀"),
    ("罚送", "发送"),
    ("发简人", "发件人"),
    ("新件", "信件"),
    ("导处", "导出"),
    ("亚毛", "EML"),
    ("Email文件", "EML文件"),
    ("热水病毒", "勒索病毒"),
    ("热氏病毒", "勒索病毒"),
    ("勒索有没有", "勒索信有没有"),
    ("解决工具", "解密工具"),
    ("解决热素", "解密勒索"),
    ("交赎进", "交赎金"),
    ("赎进", "赎金"),
    ("央本", "样本"),
    ("定薪", "定性"),
    ("丁心", "定性"),
    ("幸运分析", "行为分析"),
    ("汽动箱", "启动项"),
    ("迅机", "虚拟机"),
    ("训绩", "虚拟机"),
    ("训机", "虚拟机"),
    ("精程", "进程"),
    ("精诚", "进程"),
    ("金城", "进程"),
    ("精神网络", "进程网络"),
    ("python精神", "python进程"),
    ("Python精神", "Python进程"),
    ("精神转发", "进程转发"),
    ("经神", "进程"),
    ("网路", "网络"),
    ("刑听", "监听"),
    ("硅子文件", "规则文件"),
    ("硅子", "规则"),
    ("规制", "规则"),
    ("日子", "日志"),
    ("新线", "信息"),
    ("牙根", "压根"),
    ("榴览器", "浏览器"),
    ("千颗", "规则"),
    ("好撕一下", "测试一下"),
    ("飞架子", "飞机"),
    ("防温", "访问"),
    ("放问", "访问"),
    ("百肚", "百度"),
    ("白度", "百度"),
    ("百度点抗摩", "baidu.com"),
    ("低子", "地址"),
    ("D-子", "地址"),
    ("D字", "地址"),
    ("D子", "地址"),
    ("服务单", "服务端"),
    ("客户单", "客户端"),
    ("构单", "客户端"),
    ("扣单", "客户端"),
    ("邦宁", "绑定"),
    ("万卡", "网卡"),
    ("VBSIP地址", "VPS IP地址"),
    ("Ibdis", "IP地址"),
    ("IBT值", "IP地址"),
    ("IBD值", "IP地址"),
    ("LibD值", "IP地址"),
    ("IPDs", "IP地址"),
    ("WIP工具", "Wireshark"),
    ("wishake", "Wireshark"),
    ("Wishake", "Wireshark"),
    ("WareShake", "Wireshark"),
    ("VSHEK", "Wireshark"),
    ("BubSuite", "Burp Suite"),
    ("Bubb-suit", "Burp Suite"),
    ("BubbSuite", "Burp Suite"),
    ("Bubb叔叔", "Burp Suite"),
    ("Bub数字", "Burp Suite"),
    ("bub shoot", "Burp Suite"),
    ("bub suite", "Burp Suite"),
    ("Bub数字", "Burp Suite"),
    ("bub数字", "Burp Suite"),
    ("request hot", "request header"),
    ("hands", "headers"),
    ("usernem", "username"),
    ("enemytalking", "token"),
    ("CookieCookie", "Cookie"),
    ("cooking", "Cookie"),
    ("C型", "Cookie"),
    ("U的头", "UA头"),
    ("U头", "UA头"),
    ("心跳包", "心跳包"),
    ("商线协议", "上线协议"),
    ("商线的", "上线的"),
    ("商线", "上线"),
    ("商鲜", "上线"),
    ("商鮮", "上线"),
    ("上先", "上线"),
    ("我不修工具", "WebShell工具"),
    ("我不修", "WebShell"),
    ("Bubb叔叔", "Burp Suite"),
    ("Bubb-suit", "Burp Suite"),
    ("BubbSuite", "Burp Suite"),
    ("Bubb", "Burp"),
    ("就快點開", ""),
    ("那一把這個", ""),
    ("就快点开", ""),
    ("那一把这个", ""),
    ("小陈虚", "小程序"),
    ("小陳虛", "小程序"),
    ("隱藏精神", "隐藏进程"),
    ("那些精神", "那些进程"),
    ("精神网络", "进程网络"),
    ("精神转发", "进程转发"),
    ("精神", "进程"),
    ("经神", "进程"),
    ("网路", "网络"),
    ("YuHud", "unhide"),
    ("unhead", "unhide"),
    ("刑听", "监听"),
    ("硅子文件", "规则文件"),
    ("硅子", "规则"),
    ("规制", "规则"),
    ("日子", "日志"),
    ("新线", "信息"),
    ("牙根", "压根"),
    ("榴览器", "浏览器"),
    ("千颗", "规则"),
    ("好撕一下", "测试一下"),
    ("飞架子", "飞机"),
]

REGEX_REPLACEMENTS: list[tuple[str, str]] = [
    (r"(?i)(?<![A-Za-z])hps(?![A-Za-z])", "HTTPS"),
    (r"(?i)(?<![A-Za-z])hp(?![A-Za-z])", "HTTP"),
    (r"(?i)(?<![A-Za-z])aps(?![A-Za-z])", "HTTPS"),
    (r"(?i)(?<![A-Za-z])ap(?![A-Za-z])", "HTTP"),
    (r"(?i)(?<![A-Za-z])atps(?![A-Za-z])", "HTTPS"),
    (r"(?i)(?<![A-Za-z])atp(?![A-Za-z])", "HTTP"),
    (r"(?i)(?<![A-Za-z])http\s*s(?![A-Za-z])", "HTTPS"),
    (r"(?i)(?<![A-Za-z])post(?![A-Za-z])", "POST"),
    (r"(?i)(?<![A-Za-z])get(?![A-Za-z])", "GET"),
    (r"(?i)(?<![A-Za-z])put(?![A-Za-z])", "PUT"),
    (r"(?i)(?<![A-Za-z])delete(?![A-Za-z])", "DELETE"),
    (r"(?i)(?<![A-Za-z])connect(?![A-Za-z])", "CONNECT"),
    (r"(?i)(?<![A-Za-z])options(?![A-Za-z])", "OPTIONS"),
    (r"(?i)(?<![A-Za-z])head(?![A-Za-z])", "HEAD"),
    (r"(?i)(?<![A-Za-z])host(?![A-Za-z])", "Host"),
    (r"(?i)(?<![A-Za-z])cookie(?![A-Za-z])", "Cookie"),
    (r"(?i)(?<![A-Za-z])user[- ]?agent(?![A-Za-z])", "User-Agent"),
    (r"(?i)\bresponse headers\b", "response headers"),
    (r"(?i)\brequest header\b", "request header"),
    (r"(?i)(?<![A-Za-z])frp(?![A-Za-z])", "FRP"),
    (r"(?i)(?<![A-Za-z])nps(?![A-Za-z])", "NPS"),
    (r"(?i)(?<![A-Za-z])ew(?![A-Za-z])", "EW"),
    (r"(?i)(?<![A-Za-z])msf(?![A-Za-z])", "MSF"),
    (r"(?i)(?<![A-Za-z])cs(?![A-Za-z])", "CS"),
    (r"(?i)(?<![A-Za-z])c2(?![A-Za-z])", "C2"),
    (r"(?i)(?<![A-Za-z])hids(?![A-Za-z])", "HIDS"),
    (r"(?i)(?<![A-Za-z])nids(?![A-Za-z])", "NIDS"),
    (r"(?i)(?<![A-Za-z])wazuh(?![A-Za-z])", "Wazuh"),
    (r"(?i)(?<![A-Za-z])elkeid(?![A-Za-z])", "Elkeid"),
    (r"(?i)(?<![A-Za-z])yara(?![A-Za-z])", "Yara"),
    (r"(?i)(?<![A-Za-z])elk(?![A-Za-z])", "ELK"),
    (r"(?i)(?<![A-Za-z])rootkit(?![A-Za-z])", "Rootkit"),
    (r"(?i)(?<![A-Za-z])openark(?![A-Za-z])", "OpenArk"),
    (r"(?i)(?<![A-Za-z])postman(?![A-Za-z])", "Postman"),
    (r"(?i)(?<![A-Za-z])webshell(?![A-Za-z])", "WebShell"),
    (r"(?i)(?<![A-Za-z])tomcat(?![A-Za-z])", "Tomcat"),
    (r"(?i)(?<![A-Za-z])ja3s(?![A-Za-z])", "JA3S"),
    (r"(?i)(?<![A-Za-z])ja3(?![A-Za-z])", "JA3"),
    (r"(?i)(?<![A-Za-z])wireshark(?![A-Za-z])", "Wireshark"),
    (r"(?i)(?<![A-Za-z])burp suite(?![A-Za-z])", "Burp Suite"),
    (r"(?i)(?<![A-Za-z])regeorg(?![A-Za-z])", "reGeorg"),
    (r"(?i)(?<![A-Za-z])venom(?![A-Za-z])", "Venom"),
    (r"(赢){3,}", ""),
    (r"(Cn){3,}", "NC"),
    (r"(17){4,}", "17"),
    (r"(这个){3,}", "这个"),
    (r"(好先不运行啊){2,}", "好，先不运行。"),
    (r"(就快點開那一把這個|就快點開){2,}", ""),
    (r"(小程序的?){2,}", "小程序"),
]


def format_timestamp(seconds: float, sep: str = ",") -> str:
    millis = int(round((seconds - int(seconds)) * 1000.0))
    whole = int(seconds)
    if millis >= 1000:
        whole += 1
        millis -= 1000
    h = whole // 3600
    m = (whole % 3600) // 60
    s = whole % 60
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{millis:03d}"


def normalize_text(text: str) -> tuple[str, dict[str, int]]:
    counts: dict[str, int] = {}
    converted = OPENCC.convert(text)
    if converted != text:
        text = converted
        counts["繁体 -> 简体"] = counts.get("繁体 -> 简体", 0) + 1
    for src, dst in REPLACEMENTS:
        count = text.count(src)
        if count:
            text = text.replace(src, dst)
            counts[f"{src} -> {dst}"] = counts.get(f"{src} -> {dst}", 0) + count
    for pattern, dst in REGEX_REPLACEMENTS:
        text, count = re.subn(pattern, dst, text)
        if count:
            counts[f"/{pattern}/ -> {dst}"] = counts.get(f"/{pattern}/ -> {dst}", 0) + count
    return text, counts


def merge_counts(target: dict[str, int], source: dict[str, int]) -> None:
    for key, value in source.items():
        target[key] = target.get(key, 0) + value


def compact_text(text: str) -> str:
    return re.sub(r"[\s,，。.!！?？、；;:：\"'“”‘’()（）\[\]【】]+", "", text)


def simplify_repeated_text(text: str) -> tuple[str, bool]:
    compact = compact_text(text)
    if not compact:
        return "", bool(text.strip())

    for size in range(1, min(24, len(compact) // 3) + 1):
        phrase = compact[:size]
        if phrase * 3 in compact and len(compact.replace(phrase, "")) <= max(2, size // 2):
            if phrase in {"啊", "嗯", "哎", "诶", "好", "对", "是", "没", "看", "这个", "那个"}:
                return "", True
            return phrase, True

    match = re.search(r"(.{2,20})\1{3,}", compact)
    if match:
        phrase = match.group(1)
        if phrase in {"这个", "那个", "没有", "是吧", "对吧", "看一下", "好好"}:
            return "", True
        return phrase, True
    return text, False


def clean_segment_repetition(segments: list[dict]) -> tuple[list[dict], dict[str, int]]:
    cleaned: list[dict] = []
    counts = {
        "segments_removed": 0,
        "segments_simplified": 0,
        "consecutive_removed": 0,
        "nearby_noise_removed": 0,
        "nearby_repeat_removed": 0,
        "low_conf_filler_removed": 0,
    }
    last_compact = ""
    run_count = 0
    last_noise_time: dict[str, float] = {}
    recent_phrase: dict[str, tuple[float, int]] = {}
    repeated_noise = {"就快點開", "就快点开", "那一把這個", "那一把这个", "先不运行啊", "赢", "NC"}
    low_conf_fillers = {
        "这",
        "那",
        "哎",
        "啊",
        "好",
        "所以",
        "平时",
        "尽管",
        "应该是",
        "对吧",
        "是吧",
        "这个",
        "那个",
        "哪个呢",
        "哪个是哪个呢",
        "哪个呢是",
        "这个是哪个呢",
        "知道吧",
        "我去",
        "你妈的",
        "我来说",
        "我怎么说",
        "看起来",
        "一个个字",
        "好拖过来",
        "好拖过去",
    }

    for seg in segments:
        item = dict(seg)
        text = str(item.get("text", "")).strip()
        simplified, changed = simplify_repeated_text(text)
        simplified = simplified.strip()
        if changed:
            if not simplified:
                counts["segments_removed"] += 1
                continue
            counts["segments_simplified"] += 1
            item["text"] = simplified

        compact = compact_text(str(item.get("text", "")))
        start = float(item.get("start", 0.0))
        avg_logprob = float(item.get("avg_logprob", 0.0))
        compression = float(item.get("compression_ratio", 0.0))

        if compact in low_conf_fillers and (avg_logprob < -0.85 or compression > 3.0):
            counts["low_conf_filler_removed"] += 1
            continue

        if compact in repeated_noise:
            last_time = last_noise_time.get(compact)
            last_noise_time[compact] = start
            if last_time is not None and start - last_time <= 45:
                counts["nearby_noise_removed"] += 1
                continue

        if compact and len(compact) <= 36:
            last = recent_phrase.get(compact)
            if last and start - last[0] <= 35:
                repeat_count = last[1] + 1
            else:
                repeat_count = 1
            recent_phrase[compact] = (start, repeat_count)
            if repeat_count > 2 and (avg_logprob < -0.75 or compression > 2.5 or len(compact) <= 8):
                counts["nearby_repeat_removed"] += 1
                continue

        if compact and compact == last_compact:
            run_count += 1
        else:
            last_compact = compact
            run_count = 1

        if compact and run_count > (1 if compact in {"好", "嗯", "啊", "哎", "诶", "这个", "那个", "没有"} else 2):
            counts["consecutive_removed"] += 1
            continue
        cleaned.append(item)
    return cleaned, counts


def to_srt(segments: list[dict]) -> str:
    blocks = []
    n = 1
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        blocks.append(
            f"{n}\n{format_timestamp(seg['start'], ',')} --> {format_timestamp(seg['end'], ',')}\n{text}\n"
        )
        n += 1
    return "\n".join(blocks).strip() + "\n"


def to_vtt(segments: list[dict]) -> str:
    blocks = ["WEBVTT\n"]
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        blocks.append(f"{format_timestamp(seg['start'], '.')} --> {format_timestamp(seg['end'], '.')}\n{text}\n")
    return "\n".join(blocks).strip() + "\n"


def timestamped_text(segments: list[dict]) -> str:
    lines = []
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if text:
            lines.append(f"[{format_timestamp(seg['start'], '.')} --> {format_timestamp(seg['end'], '.')}] {text}")
    return "\n".join(lines).strip() + "\n"


def plain_text(segments: list[dict], target_len: int = 180) -> str:
    paragraphs = []
    current = ""
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        if current and len(current) + len(text) > target_len:
            paragraphs.append(current)
            current = text
        else:
            current = current + text if current else text
        if current and current[-1:] in "。！？；;!?" and len(current) >= 80:
            paragraphs.append(current)
            current = ""
    if current:
        paragraphs.append(current)
    return "\n\n".join(paragraphs).strip() + "\n"


def write_markdown(path: Path, data: dict) -> None:
    segments = data.get("segments", [])
    body = [
        f"# {Path(data.get('source', '')).stem}",
        "",
        f"- Source: `{data.get('source', '')}`",
        f"- Model: `{data.get('model', '')}`",
        f"- Device: `{data.get('device', '')}`",
        f"- Duration: `{format_timestamp(float(data.get('duration', 0)), '.')}`",
        f"- Language: `{data.get('language', 'zh')}`",
        "- Postprocess: `term normalization applied`",
        "",
        "## Plain Transcript",
        "",
        plain_text(segments).rstrip(),
        "",
        "## Timestamped Transcript",
        "",
        timestamped_text(segments).rstrip(),
        "",
    ]
    path.write_text("\n".join(body), encoding="utf-8")


def normalize_one(json_path: Path) -> dict:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    for seg in data.get("segments", []):
        text, seg_counts = normalize_text(str(seg.get("text", "")))
        if "勒索病毒" in str(data.get("source", "")):
            text, phone_count = re.subn("手机", "主机", text)
            if phone_count:
                seg_counts["勒索上下文：手机 -> 主机"] = seg_counts.get("勒索上下文：手机 -> 主机", 0) + phone_count
        seg["text"] = text
        merge_counts(counts, seg_counts)
    cleaned_segments, repetition_counts = clean_segment_repetition(data.get("segments", []))
    data["segments"] = cleaned_segments
    text, text_counts = normalize_text("".join(str(seg.get("text", "")).strip() for seg in data.get("segments", [])))
    merge_counts(counts, text_counts)
    data["text"] = text
    data["postprocess"] = {
        "term_normalization_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "replacement_counts": counts,
        "repetition_cleanup": repetition_counts,
    }
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    out_dir = json_path.parent
    segments = data.get("segments", [])
    (out_dir / "transcript.txt").write_text(plain_text(segments), encoding="utf-8")
    (out_dir / "transcript_timestamps.txt").write_text(timestamped_text(segments), encoding="utf-8")
    (out_dir / "transcript.srt").write_text(to_srt(segments), encoding="utf-8")
    (out_dir / "transcript.vtt").write_text(to_vtt(segments), encoding="utf-8")
    write_markdown(out_dir / "transcript.md", data)
    return {"dir": str(out_dir), "source": data.get("source", ""), "counts": counts}


def main() -> int:
    reports = []
    for json_path in sorted(OUTPUT_ROOT.glob("*/transcript.json")):
        reports.append(normalize_one(json_path))

    lines = [
        "# 术语校订报告",
        "",
        f"- 校订时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 处理文稿数：{len(reports)}",
        "",
        "| 文稿 | 替换次数 | 输出目录 |",
        "|---|---:|---|",
    ]
    for item in reports:
        total = sum(item["counts"].values())
        name = Path(item["source"]).name
        lines.append(f"| {name} | {total} | `{item['dir']}` |")

    lines.append("")
    lines.append("## 替换明细")
    for item in reports:
        if not item["counts"]:
            continue
        lines.append("")
        lines.append(f"### {Path(item['source']).name}")
        for key, value in sorted(item["counts"].items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"- {key}: {value}")
    (OUTPUT_ROOT / "normalization_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"normalized {len(reports)} transcript(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
