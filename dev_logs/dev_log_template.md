# Dev Log — Week of 2026-05-24

## Progress

### 05-24
- Implemented a simple eval harness using keyword matching. 
- After running the first evaluation, here's what I found:
    - Each reasoning step Claude may uses multiple tools, not just a single tool. 
    - If a tool fail on the first step, Claude will retry on the second step. As an example, the tool `get_issues_summary()` returned `404` when running the eval. After the tool failed, Claude did not give up but instead tried to use that tool again. Claude stopped using the tool after a second failure.
    - One of the description was not thorough. During the eval, Claude was tasked to answer the question: "Is anthropics/claude-cookbooks gaining or losing momentum over the last 6 months?" 
        - On the first step, Claude decided to call the tool `get_recent_commits()` with 180 days as a parameter.  
        - However, on the second step it called the same tool again but this time changing 180 days to 90 days. 
        - Intuitively, this look like a detour - the 90 days trend should be already included in the 180 days result.
        - After careful review, I found that the tool `get_recent_commits()` only returns items from the first page. My best guess is Claude did not get the full commit history of 180 days and decided to call again with a shorter time frame. 
        - I decided to update the description of the tool so that Claude has more context about the capabilities of the tool. 
- I also noticed that Sonnet 4.6 consumes tokens very fast. Five simple calls cost about $0.3, and if we continue to scale and repeat daily, we may end up ~$100 dollars when reaching MVP. 
- Actions: 
    1. Update tool description and re-run tools. All current eval questions should not take on multiple steps. 
    2. Use Haiku instead of Sonnet to reduce cost.
    3. Research on caching that may further reduce amortized cost. 
    4. If cost still remain high, shorten tool response.

### 05-25



### 05-26



### 05-27



## Issues

### Long-term
- [ ] ...

### Short-term
- [ ] ...

## Decisions & Rationale
> Key choices made this week and why — useful for future reference.

- **[topic]**: ...

## Next Week
- [ ] ...

## Notes
> Scratch space — observations, questions, things to revisit.
- [Enhancement]
