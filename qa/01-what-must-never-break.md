# Exercise 1: What must never break

Before writing any test, decide what you are protecting.

## Your turn

1. Pick an app. One you work on, one you use, or Book Nook.
2. List **five things that must never break**. Say what a person would suffer, not which
   function might fail.
3. Beside each, write the **cheapest test that would see it break**. Cheap means quick to
   write, quick to run and rarely wrong. A test that could pass while the thing is broken
   does not count.

| Must never break | Cheapest test that would see it |
| --- | --- |
| 1. | |
| 2. | |
| 3. | |
| 4. | |
| 5. | |

Try it before reading on.

## A model answer for Book Nook

Yours may differ. What matters is that you can defend each line.

| Must never break | Cheapest test that would see it |
| --- | --- |
| 1. A book is never promised to two readers. | Two borrow requests that really overlap, against a real PostgreSQL. A test with a fake database cannot see this. (`tests/test_race.py`) |
| 2. Nobody can act as someone else: return their book, or add books without being the librarian. | API tests that try, and expect to be refused. No browser needed. (`tests/test_api.py`) |
| 3. A reader never holds more than three books. | A rule test: borrow three, try a fourth. (`tests/test_rules.py`) Two borrows at once need the overlap test as well. |
| 4. The due date is right, and late books are marked. | A rule test with the date fixed, checking the due day and the day after. (`tests/test_rules.py`) |
| 5. A reader can sign in, borrow and return in a real browser. | One browser smoke test. It is the slowest here, but only it sees a broken form or button. (`e2e/tests/smoke.spec.ts`) |

Left off on purpose: the privacy link, the speed of the list, where the button sits on a
phone. They matter, but nobody loses a book. Try `docs/BUGS.md` and see which of the five
tests would notice each planted bug.
