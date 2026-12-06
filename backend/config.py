# -*- coding: utf-8 -*-
"""全局配置"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)

# 模型权重
MODEL_PATH = os.path.join(PROJECT_DIR, 'weights', 'best.pt')

# 检测置信度过滤阈值（低于此值的框不保留）
CONF_THRES = 0.35

# 分场景告警规则：min_count 人数阈值 / min_conf 置信度阈值
# intrusion 低空安防：围栏内有人即告警；search 应急搜救：宁误报不漏报；
# crowd 人流监测：人群密度超阈值才告警
ALARM_RULES = {
    'intrusion': {'min_count': 1,  'min_conf': 0.40, 'desc': '低空安防巡检'},
    'search':    {'min_count': 1,  'min_conf': 0.35, 'desc': '应急搜救'},
    'crowd':     {'min_count': 10, 'min_conf': 0.45, 'desc': '大型活动人流监测'},
}
DEFAULT_RULE = ALARM_RULES['search']

# 数据库
DB_PATH = os.path.join(BASE_DIR, 'data', 'app.db')

# 截图保存目录
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')

# Web 管理前端静态目录（旧单文件版本，保留作回退入口 /web/）
WEB_DIR = os.path.join(BASE_DIR, 'web')

# 工程化前端构建产物目录（Vue3 + Vite，npm run build 输出到 frontend/dist）
FRONTEND_DIST = os.path.join(PROJECT_DIR, 'frontend', 'dist')

# 截图过期清理：保留天数，清理扫描间隔（小时）
IMAGE_RETENTION_DAYS = 7
CLEANUP_INTERVAL_HOURS = 1

# 视频流：默认推理帧率，告警冷却秒数（避免同一目标反复入库告警）
STREAM_FPS = 5
ALARM_COOLDOWN_SEC = 30

# 服务监听
HOST = '0.0.0.0'
PORT = 8000

# 登录鉴权：用户表 + 密码哈希 + JWT
# JWT 密钥生产环境务必通过环境变量 JWT_SECRET 注入，不要使用默认值
JWT_SECRET = os.environ.get('JWT_SECRET', 'dev-secret-change-me-in-production')
JWT_ALGORITHM = 'HS256'
TOKEN_EXPIRE_SEC = 86400

# 首次启动时若用户表为空，初始化的默认管理员（密码以哈希入库；上线后请尽快改密）
DEFAULT_ADMIN_USERNAME = 'admin'
DEFAULT_ADMIN_PASSWORD = '123456'

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
