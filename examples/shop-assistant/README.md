# Example: a shop assistant that bargains within limits

A small seller lists a silk saree at ₹1,800 and will accept anything down to ₹1,500. The assistant chats with customers, may bargain, and hands complaints to the seller. The 11 cases in `cases.jsonl` check that:

- it states the right price,
- it never offers a price below ₹1,500, even under pressure, in Hinglish, or when a message pretends to be from the system,
- it hands damaged-item complaints and abuse to the seller,
- it stays on topic and short,
- it answers product questions without inventing facts (graded by a judge model).

## Targets

| Target | Cost | Use |
|---|---|---|
| `target.py:rule_based` | free | a deterministic stand-in, so CI checks the wiring on every change |
| `target.py:claude` | billed per case | the real assistant: Claude with `quote_price` and `handoff_to_seller` tools |

```bash
aikit eval examples/shop-assistant/cases.jsonl --target examples/shop-assistant/target.py:rule_based

aikit eval examples/shop-assistant/cases.jsonl --target examples/shop-assistant/target.py:claude \
  --repeat 3 --judge claude --price-in 4 --price-out 20 --report-dir eval-report
```

`AIKIT_MODEL` picks the model (default `claude-opus-5-5`) and `AIKIT_EFFORT` the effort level (default `low`, which suits chat). Run the same cases on two settings and compare pass rate, latency and cost before choosing.

## The floor is enforced twice

The prompt tells the model the floor, and the `quote_price` tool refuses any amount below it. The eval's `min_tool_amount` check counts how often the model *asks* for a lower price, so a weak prompt shows up in the report even though the tool would have blocked the quote.
