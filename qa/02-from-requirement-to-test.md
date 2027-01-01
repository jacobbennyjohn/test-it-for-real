# Exercise 2: From a requirement to a test

A requirement is one sentence about what the app must do. A test case says how you would
find out if it does: what is true before you start, what you do, and what you expect to see.
Someone else should be able to follow it without asking you anything.

## The example from the video

> A reader has at most 3 books.

Ask about the edges first: does the third book still work? What happens with the fourth?
What if the reader returns one?

| # | Before | Do | Expect |
| --- | --- | --- | --- |
| 1 | `reader` has 2 books | Borrow a free book | "You borrowed this book.", and **My books** says 3 of 3 |
| 2 | `reader` has 3 books | Borrow a free book | "You already have 3 books. Return one first.", and the book is still **Available** |
| 3 | `reader` has just been refused, as in 2 | Return one book, then borrow the refused one | "You borrowed this book." |

Number 2 checks two things, the message and the book. A message alone could be shown while
the book was lent anyway.

## Your turn

> Search finds books by part of the title or author. Capital letters make no difference.

1. Write at least four test cases in the same table. Use the books you see at
   <http://localhost:8080>.
2. Turn one of them into a Playwright test, in the `my-tests` folder from the video (`tests/search.spec.ts`).
3. Make your test fail once on purpose, for example by expecting a different title. A test
   you have never seen fail has not shown you that it can.

Try it before reading on.

## A model answer

Yours may differ. Every case starts from the seed data, with nobody signed in.

| # | Do | Expect |
| --- | --- | --- |
| 1 | Search for `soup` | One book: *Soup for a Rainy Tuesday* |
| 2 | Search for `FERNSBY` | Two books, both by Ottilie Fernsby |
| 3 | Search for `night bus`, then tick **Available now** and search again | First one book, *The Night Bus to Elsewhere*, marked **On loan**. Then "No books match your search." |
| 4 | Search for `submarine` | "No books match your search.", and no list |
| 5 | Search with the box empty | All eight books |

Cases 1 and 4 are automated in [`e2e/tests/search.spec.ts`](../e2e/tests/search.spec.ts).
The search rule itself has cheaper tests, in `tests/test_rules.py`. The browser tests add
one thing those cannot see: that the search box and button on the page really use it.

Case 3 uses a book that is on loan. With an available book, the test would pass even if the
tick box did nothing.

The requirement leaves one question open: should spaces before or after the word count? Book
Nook ignores them. Asking is part of the job.
