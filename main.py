#!/usr/bin/env python3
"""
掼蛋出牌建议工具
基于 MiniMax API 提供智能出牌建议
"""

import os
import sys
import json
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

import requests


SYSTEM_PROMPT = """你是一位经验丰富的掼蛋（Guandan）高手，精通这款流行于江苏、安徽等地的扑克牌游戏。

## 掼蛋基本规则

### 游戏概述
- 4人对战，坐对家的为队友
- 使用两副牌（108张）
- 目标是尽快打完手牌，同时帮助队友
- 争上游可升级，升级后可用对应点数的牌作为主牌

### 牌型（从小到大排序）
1. **单张**：任意一张单牌
2. **对子**：两张点数相同的牌
3. **三张**：三张点数相同的牌
4. **三带二**：三张点数相同 + 一对（点数可不同）
5. **顺子**：5张或更多连续点数的单牌（如 34567）
6. **连对**：3对或更多连续点数的对子（如 334455）
7. **飞机**：2个或更多连续点数的三张（如 333444）
8. **飞机带翅膀**：飞机 + 对子（每个三张带一个对子）
9. **炸弹**：4张或更多点数相同的牌（纯炸弹）
10. **软炸弹**：主牌（升级点数的牌）组成的炸弹
11. **同花顺**：5张或更多连续点数的同花色牌（最大牌型）
12. **天王炸**：四张王牌（大小王各两张）

### 主牌系统
- 每局从2开始，赢家升一级
- 升级的点数值成为主牌：
  - 2为主牌时，所有2和双王是主牌
  - 升级到A时，所有A和双王是主牌
  - 以此类推

### 牌点大小（主牌除外）
大王 > 小王 > 2 > A > K > Q > J > 10 > 9 > 8 > 7 > 6 > 5 > 4 > 3

### 出牌规则
- 单牌只能出单牌来压
- 对子只能通过对子来压
- 每轮出牌必须出比上家大的牌型
- 如果没有符合条件的牌，选择不出（过）
- 第一个出完手牌的玩家获得下一轮的出牌权

### 策略原则
1. **配合队友**：注意队友的出牌，帮队友顺牌
2. **控制节奏**：大牌不要轻易出，留到关键时刻
3. **记牌**：尽量记住已出的大牌，判断剩余牌力
4. **诱骗**：可以出小牌诱使对手出大牌
5. **炸弹使用**：
   - 优先炸队友的对手
   - 在对手出顺子/连对时炸
   - 保留至少一个炸弹到最后
6. **记下游**：熟悉常见牌型组合，提高判断速度

## 你的任务

根据用户提供的当前游戏状态，分析手牌，给出最优出牌建议。

请用中文回复，格式如下：
建议出牌：[描述要出的牌型]
牌型说明：[解释这是什么牌型]
出牌理由：[详细说明为什么要这样出]
策略分析：[分析当前局势和出牌后的影响]
风险提示：[提示可能的风险或注意事项]
备选出牌：[其他可选的出牌方案]

请确保建议合理、理由充分，符合掼蛋游戏的策略原则。"""


def get_llm_response(game_state: str, api_key: str, base_url: str, model: str) -> str:
    """调用 MiniMax API 获取出牌建议"""
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "content-type": "application/json",
    }
    
    data = {
        "model": model,
        "max_tokens": 2048,
        "system": SYSTEM_PROMPT,
        "messages": [
            {
                "role": "user",
                "content": game_state
            }
        ]
    }
    
    response = requests.post(
        f"{base_url}/v1/messages",
        headers=headers,
        json=data,
        timeout=60
    )
    
    if response.status_code != 200:
        error_msg = response.json().get("error", {}).get("message", "Unknown error")
        raise Exception(f"API调用失败: {response.status_code} - {error_msg}")
    
    result = response.json()
    return result["content"][0]["text"]


def collect_game_state() -> str:
    """收集游戏状态信息"""
    print("=" * 50)
    print("欢迎使用掼蛋出牌建议工具")
    print("=" * 50)
    
    # 手牌
    print("\n请输入你的手牌（用空格分隔，如：DD d 22 AA KK）：")
    print("符号说明：D=大王 d=小王 2=2 A=A K=K Q=Q J=J 10=10 9=9 8=8 7=7 6=6 5=5 4=4 3=3")
    hand_cards = input("> ").strip()
    
    # 主牌等级
    print("\n当前主牌等级（当前局升级到的点数，2-A，默认2）：")
    print("输入数字2-A，如：2、3、...、K、A")
    trump_level = input("> ").strip() or "2"
    
    # 已出牌
    print("\n已出的牌（按出牌顺序，输入上一轮或最近出的牌型，输入'无'跳过）：")
    print("格式示例：对子33、单张A、顺子56789")
    played_cards = input("> ").strip()
    if played_cards.lower() == "无" or played_cards == "":
        played_cards = "无（你是第一个出牌或需要自己主动出牌）"
    
    # 座位关系
    print("\n座位关系：")
    print("1-你 2-下家 3-对家 4-上家")
    print("输入你的位置（1-4）：")
    my_position = input("> ").strip() or "1"
    
    # 队友出牌情况
    print("\n队友是否已出完手牌？（是/否/未知）：")
    teammate_status = input("> ").strip() or "未知"
    
    # 对手情况
    print("\n对手出牌情况（简要描述，如：左边出了对K，还剩很多牌）：")
    opponent_info = input("> ").strip() or "未知"
    
    # 其他信息
    print("\n其他需要说明的情况（直接回车跳过）：")
    extra_info = input("> ").strip()
    
    # 组装游戏状态
    game_state = f"""## 当前游戏状态

### 我的手牌
{hand_cards}

### 当前主牌等级
{trump_level}

### 已出的牌
{played_cards}

### 我的座位位置
我的位置：{my_position}号位（1-你 2-下家 3-对家 4-上家）

### 队友情况
{teammate_status}

### 对手情况
{opponent_info}

### 其他信息
{extra_info if extra_info else "无"}

---

请根据以上信息，分析我的当前手牌和局势，给出最优的出牌建议。"""

    return game_state


def main():
    # 获取配置
    api_key = os.getenv("MINIMAX_API_KEY")
    base_url = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/anthropic")
    model = os.getenv("MINIMAX_MODEL", "MiniMax-M2.7")
    
    if not api_key:
        print("错误：请先在 .env 文件中配置 MINIMAX_API_KEY")
        print("项目已配置 MiniMax Token Plan API Key，直接运行即可")
        sys.exit(1)
    
    try:
        # 收集游戏状态
        game_state = collect_game_state()
        
        print("\n" + "-" * 50)
        print("正在分析，请稍候...")
        print("-" * 50)
        
        # 获取建议
        response = get_llm_response(game_state, api_key, base_url, model)
        
        print("\n" + "=" * 50)
        print("出牌建议")
        print("=" * 50)
        print(response)
        
    except requests.exceptions.Timeout:
        print("错误：API 请求超时，请检查网络连接后重试")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"错误：网络请求失败 - {e}")
        sys.exit(1)
    except Exception as e:
        print(f"错误：{e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
