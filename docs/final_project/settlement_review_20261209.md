# Settlement review and holdout implementation status — 9 December 2026

**Status: calendar-only synthetic checks passed; real holdout account not implemented or evaluated.**

The SEC states that the standard cycle for covered U.S. securities moved from T+3 to T+2 on 5 September 2017 and from T+2 to T+1 on 28 May 2024. Sources: [SEC 2017](https://www.sec.gov/newsroom/press-releases/2017-68-0) and [SEC 2024](https://www.sec.gov/newsroom/press-releases/2024-62). These rules do not by themselves prove when a particular broker makes sale proceeds available for new purchases or when shares can be resold in a specific account.

The development `nested_account.py` releases sale proceeds and allows resale at the open one supplied session after the standard settlement session: index offsets 4 for T+3 and 3 for T+2. It rejects 2024+ input and has **no T+1 implementation**. Development results are unchanged. The separate synthetic calendar helper models a T+1 offset of 2 for dates from 28 May 2024. This is a deliberately conservative simulation convention, not a broker-verified operational rule.

Illustration using the supplied sessions 24, 28, 29 and 30 May 2024: a 24 May T+2 trade and a 28 May T+1 trade both settle on 29 May; the conservative simulated release is the next supplied open, 30 May. These dates are a calendar fixture only and contain no market price or holdout return. Actual settlement calendars and US market sessions should be reconciled for the complete evaluated period; the helper does not infer broker, bank-holiday or exceptional-market closures.

The 2024–2025 engine must not be implemented merely by deleting the date guard. Before opening evaluation, implement and review the T+1 boundary in an explicitly guarded runner, use the chosen starting account and final close, enforce source and configuration hashes, test orders, corporate actions, 95% recovery, risk precedence and end-of-period accounting, and establish how exposure uncertainty is reported. The user personally reports not seeing holdout strategy performance/NAV; earlier data exposure and other people’s exposure remain unconfirmed. The existing research lock is development-only and is not authorization to open holdout.

An isolated 2024 synthetic account copy accepts only its built-in, invented constant-price fixture and refuses altered bars, decisions and market signals. It uses the calendar helper for settlement, without changing the locked development engine. In that fixture a sale at the 3 June open remains in receivables through 4 June and becomes available at the 5 June open; a later position remains open at the final simulated close. These checks are not a real 2024 account, a broker test, a full audit of every risk state, or a holdout runner.

Validation: 32 development/synthetic tests and 23 risk tests passed on one Mac. These are not independent broker validation or cross-platform reproduction. No holdout price data or performance was accessed in this review.
