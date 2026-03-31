# 掼蛋出牌建议工具

基于 MiniMax Token Plan API 的智能掼蛋出牌建议工具。

## 功能

- 输入手牌和当前游戏状态
- 获取 MiniMax 提供的出牌建议和理由
- 支持详细的牌型分析和策略建议

## Web 界面（推荐）

```bash
cd projects/guandan-advisor
uv run python app.py
```

然后打开浏览器访问 http://localhost:8000

---

## 命令行模式

项目已内置 MiniMax API Key，直接运行即可：

```bash
cd projects/guandan-advisor
uv run python main.py
```

如需使用自己的 API Key，编辑 `.env` 文件：

```
MINIMAX_API_KEY=your-api-key-here
```

## 手牌输入格式

使用以下符号表示牌面：

| 符号 | 含义 |
|------|------|
| D | 钻（大王）|
| d | 小王 |
| 2 | 2 |
| A | A |
| K | K |
| Q | Q |
| J | J |
| 10 | 10 |
| 9 | 9 |
| 8 | 8 |
| 7 | 7 |
| 6 | 6 |
| 5 | 5 |
| 4 | 4 |
| 3 | 3 |

各牌型之间用空格分隔，例如：

```
DD d 22 AA KK QQ JJ 10 10 99 88 77 66 55 44 33
```

表示：一对大王、一对小王、一对2、一对A、一对K、一对Q、一对J、一对10、一对9、一对8、一对7、一对6、一对5、一对4、一对3

## 注意事项

- API 费用由使用者自行承担（MiniMax Token Plan）
- 建议仅供参考，实际出牌还需结合具体局势判断
