# Planted bugs

These are deliberate, and all are **off** unless you name them. Spoilers below.

Switch on one or more, separated by commas. This restarts the site with them.

```sh
# macOS, Linux, WSL
BOOKNOOK_BUGS=slow-list,dead-link docker compose up -d --wait
```

```powershell
# Windows PowerShell
$env:BOOKNOOK_BUGS="slow-list,dead-link"; docker compose up -d --wait
```

To switch them off, run `docker compose up -d --wait` without the variable (in
PowerShell, first `Remove-Item Env:BOOKNOOK_BUGS`). A misspelled name stops the site
from starting; `docker compose logs web` says why.

| Name | What you see | Where to look |
| --- | --- | --- |
| `slow-list` | The list of books arrives after a random delay of 0 to 3 seconds, on the page and in `GET /api/books`. | `/` |
| `double-borrow` | Two readers can both be told "You borrowed this book." Only the later one really has it. | a book page |
| `off-by-one-due` | A borrowed book is due in 13 days instead of 14. | the due date |
| `dead-link` | The footer's **Privacy** link gives "There is no page here." (404). | any page |
| `moved-button` | On screens up to 600 pixels wide, **Borrow** sits at the top left, over the site name. Wide screens look normal. | a book page on a phone |

## Seeing `double-borrow` by hand

1. Switch it on.
2. In a normal window, sign in as `reader`. In a private window, sign in as `reader2`.
3. Open the same available book in both.
4. Click **Borrow** in one, then in the other, within one second. (The bug adds a
   one-second pause to make this possible.)

Both say you borrowed it. One of them also says "On loan", and that reader's **My books**
does not list it.
