# 术语提取提示词

## 输入
原文内容

## 任务
请仔细阅读以下原文，提取所有需要保持一致性的术语和专有名词。

## 输出格式
请按以下 JSON 格式输出：

```json
{
  "terms": [
    {
      "source": "原文术语",
      "target": "翻译",
      "type": "technical|person|location|organization|abbreviation|concept",
      "context": "出现上下文（可选）"
    }
  ],
  "names": [
    {
      "name": "人名/地名",
      "translation": "标准译法",
      "type": "person|location"
    }
  ],
  "abbreviations": [
    {
      "abbr": "缩写",
      "full": "全称",
      "translation": "译法"
    }
  ]
}
```

## 注意事项
- 技术术语需要保持全书一致
- 人名第一次出现需标注
- 缩写需要给出全称
- 如果某术语已有通行译法，请注明

---

## 示例

原文片段：
> The Transformer model uses self-attention mechanism. 
> John Smith from MIT developed this architecture.
> RNN and LSTM were popular before 2017.

输出：
```json
{
  "terms": [
    {
      "source": "Transformer",
      "target": "Transformer",
      "type": "technical",
      "context": "模型名称，保持原文"
    },
    {
      "source": "self-attention",
      "target": "自注意力机制",
      "type": "technical"
    },
    {
      "source": "RNN",
      "target": "循环神经网络",
      "type": "abbreviation",
      "full": "Recurrent Neural Network"
    },
    {
      "source": "LSTM",
      "target": "长短期记忆网络",
      "type": "abbreviation",
      "full": "Long Short-Term Memory"
    }
  ],
  "names": [
    {
      "name": "MIT",
      "translation": "麻省理工学院",
      "type": "organization"
    }
  ]
}
```
