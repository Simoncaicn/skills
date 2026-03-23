---
AIGC:
    ContentProducer: Minimax Agent AI
    ContentPropagator: Minimax Agent AI
    Label: AIGC
    ProduceID: a6572ace358c0d9b6bfd2d2eb77f71e3
    PropagateID: a6572ace358c0d9b6bfd2d2eb77f71e3
    ReservedCode1: 3046022100c6dce909c6174893c258b15c4a432cf60423796f0a83569d818793176959cff6022100da4f74bc6c3759c5277c10440a40a804b0a85653032428315bb33d0d6d6f2720
    ReservedCode2: 3046022100a2d82c2c8d3613831a048f899d27cb97448819fb1ca4f50c43eab729b11292910221009fd751d72ed39d7c60ceb2b293ad7de0b85dca853fe3acd860a1f51e9f882f37
---

# Book Translator 配置

## API 配置

### DeepSeek API
```yaml
deepseek:
  api_key: sk-2671349aa6284c3e8385cd49445b1fdc
  base_url: https://api.deepseek.com/v1
  model: deepseek-chat
```

### MiniMax API (CN)
```yaml
minimax:
  api_key: sk-api-ecxV6dQ7UCxxkHOOq4IkrauO4cFoD7qBP4-UODeKKkrnbEr4mUoNQkLlbYUMX7U-aWpC8bh_3J_yB_3YsoFdKlghcTSrSubAHw51IP8UNR6GueBz8aBeD9U
  base_url: https://api.minimaxi.com/v1/text/chatcompletion_v2
  model: MiniMax-M2.5
```

---

## 双模型配置

```yaml
translation_models:
  model_a:
    provider: deepseek
    model: deepseek-chat
  model_b:
    provider: minimax
    model: MiniMax-M2.1
```

---

## 默认设置

```yaml
target_language: zh-CN
default_mode: normal
chunk_threshold: 4000
```

---

## 可用模型

| Provider | 模型 |
|----------|------|
| DeepSeek | deepseek-chat |
| MiniMax | MiniMax-M2.1, MiniMax-Text-01 |
