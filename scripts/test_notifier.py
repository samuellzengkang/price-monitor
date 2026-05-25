"""测试推送通知模块"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.alerts.notifier import (
    WeComNotifier,
    FeishuNotifier,
    DingTalkNotifier,
    MultiPlatformNotifier,
)


def test_notifiers():
    """测试所有推送平台"""
    print("=" * 60)
    print("推送通知模块测试")
    print("=" * 60)

    # 测试告警数据
    test_alert = {
        "product_name": "测试商品-宝马钥匙电池",
        "platform": "tmall",
        "message": "价格下降超过5%",
        "new_price": 8.78,
        "old_price": 9.50,
        "change_pct": -0.077,
        "product_url": "https://detail.tmall.com/item.htm?id=648896378573",
    }

    # 1. 测试企业微信
    print("\n--- 企业微信 ---")
    wecom = WeComNotifier()
    print(f"Webhook配置: {'已配置' if wecom.webhook_url else '未配置'}")
    if wecom.webhook_url:
        result = wecom.send_price_alert(test_alert)
        print(f"推送结果: {result}")
    else:
        print("模拟推送（Webhook未配置）:")
        print(f"  商品: {test_alert['product_name']}")
        print(f"  当前价格: ¥{test_alert['new_price']:.2f}")
        print(f"  变化: {test_alert['message']}")

    # 2. 测试飞书
    print("\n--- 飞书 ---")
    feishu = FeishuNotifier()
    print(f"Webhook配置: {'已配置' if feishu.webhook_url else '未配置'}")
    if feishu.webhook_url:
        result = feishu.send_price_alert(test_alert)
        print(f"推送结果: {result}")
    else:
        print("模拟推送（Webhook未配置）:")
        print(f"  商品: {test_alert['product_name']}")
        print(f"  当前价格: ¥{test_alert['new_price']:.2f}")

    # 3. 测试钉钉
    print("\n--- 钉钉 ---")
    dingtalk = DingTalkNotifier()
    print(f"Webhook配置: {'已配置' if dingtalk.webhook_url else '未配置'}")
    print(f"签名密钥: {'已配置' if dingtalk.secret else '未配置'}")
    if dingtalk.webhook_url:
        result = dingtalk.send_price_alert(test_alert)
        print(f"推送结果: {result}")
    else:
        print("模拟推送（Webhook未配置）:")
        print(f"  商品: {test_alert['product_name']}")
        print(f"  当前价格: ¥{test_alert['new_price']:.2f}")

    # 4. 测试多平台推送器
    print("\n--- 多平台推送器 ---")
    multi = MultiPlatformNotifier()
    platforms = multi.get_configured_platforms()
    print(f"已配置平台: {platforms if platforms else '无'}")

    if platforms:
        results = multi.send_alert(test_alert)
        print(f"推送结果:")
        for r in results:
            print(f"  {r['platform']}: {'成功' if r['is_pushed'] else '失败'}")
    else:
        print("暂无配置的推送平台，请配置Webhook URL后测试")

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)

    # 显示配置说明
    print("\n配置说明:")
    print("1. 企业微信: 在群聊中添加机器人，获取Webhook URL")
    print("2. 飞书: 在群聊中添加机器人，获取Webhook URL")
    print("3. 钉钉: 在群聊中添加机器人，获取Webhook URL和签名密钥")
    print("4. 将URL配置到.env文件对应变量")


if __name__ == "__main__":
    test_notifiers()