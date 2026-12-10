# matrix: task
driver: event
initial: open

| state \ event | claim | yield | adopt | wait | wake | finish | cancel | reopen | note |
|---|---|---|---|---|---|---|---|---|---|
| open (initial) | [unclaimed] claim() → open | [holder] yield() → open | [claimed] adopt() → open | [holder] wait() → open | [holder, waiting] wake() → open | [holder, check] finish() → done | [holder, reason] cancel() → void | ✗ | note() — |
| done (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |
| void (terminal) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | [reason] reopen() → open | note() — |

notes:
- claim requires the task to be open and unclaimed.
- yield, wait, wake, finish and cancel require the current session to hold the task.
- adopt requires the task to be claimed by another session.
- note is internal in every state and does not change progress.
