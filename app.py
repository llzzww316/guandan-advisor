#!/usr/bin/env python3
"""
掼蛋出牌建议工具 - FastAPI Web 服务
基于 MiniMax API 提供智能出牌建议
"""

import os
import sys
from contextlib import asynccontextmanager
from dotenv import load_dotenv

load_dotenv()

import requests
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# ============== LLM 逻辑（复用 main.py） ==============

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


# ============== FastAPI 应用 ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🎴 掼蛋出牌建议服务已启动")
    yield
    print("👋 服务已关闭")


app = FastAPI(
    title="掼蛋出牌建议",
    description="基于 MiniMax API 的智能掼蛋出牌建议工具",
    version="0.2.0",
    lifespan=lifespan,
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")


class AdviseRequest(BaseModel):
    hand_cards: str = Field(..., description="手牌，如：DD d 22 AA KK")
    trump_level: str = Field(default="2", description="主牌等级 2-A")
    played_cards: str = Field(default="无", description="已出的牌")
    position: int = Field(default=1, ge=1, le=4, description="座位位置 1-4")
    teammate_status: str = Field(default="未知", description="队友情况")
    opponent_info: str = Field(default="未知", description="对手出牌情况")


class AdviseResponse(BaseModel):
    success: bool
    advice: str = ""
    error: str = ""


def build_game_state(req: AdviseRequest) -> str:
    """构建游戏状态描述"""
    return f"""## 当前游戏状态

### 我的手牌
{req.hand_cards}

### 当前主牌等级
{trump_display(req.trump_level)}

### 已出的牌
{req.played_cards if req.played_cards else '无（你是第一个出牌或需要自己主动出牌）'}

### 我的座位位置
我的位置：{req.position}号位（1-你 2-下家 3-对家 4-上家）

### 队友情况
{req.teammate_status}

### 对手情况
{req.opponent_info}

---

请根据以上信息，分析我的当前手牌和局势，给出最优的出牌建议。"""


def trump_display(level: str) -> str:
    """友好的主牌等级显示"""
    level_map = {
        "2": "2（最低级）",
        "3": "3",
        "4": "4",
        "5": "5",
        "6": "6",
        "7": "7",
        "8": "8",
        "9": "9",
        "10": "10",
        "J": "J",
        "Q": "Q",
        "K": "K",
        "A": "A（最高级）",
    }
    return level_map.get(level.upper(), f"{level}（请确认输入2-A）")


@app.get("/")
async def root():
    """提供前端页面"""
    return FileResponse("static/index.html")


@app.post("/api/advise", response_model=AdviseResponse)
async def advise(req: AdviseRequest):
    """获取出牌建议"""
    api_key = os.getenv("MINIMAX_API_KEY")
    base_url = os.getenv("MINIMAX_BASE_URL", "https://api.minimaxi.com/anthropic")
    model = os.getenv("MINIMAX_MODEL", "MiniMax-M2.7")

    if not api_key:
        return AdviseResponse(
            success=False,
            error="未配置 MINIMAX_API_KEY，请在 .env 文件中配置"
        )

    try:
        game_state = build_game_state(req)
        advice = get_llm_response(game_state, api_key, base_url, model)
        return AdviseResponse(success=True, advice=advice)
    except requests.exceptions.Timeout:
        return AdviseResponse(success=False, error="API 请求超时，请稍后重试")
    except requests.exceptions.RequestException as e:
        return AdviseResponse(success=False, error=f"网络请求失败: {e}")
    except Exception as e:
        return AdviseResponse(success=False, error=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
