# Computer Organization and Design

Original study companion to David A. Patterson and John L. Hennessy, *Computer Organization and Design: The Hardware/Software Interface*, **RISC-V first edition (2017)** ([Morgan Kaufmann edition record](https://shop.elsevier.com/books/computer-organization-and-design-risc-v-edition/patterson/978-0-12-812275-4), print 9780128122754, ebook 9780128122761). This is not the 2020 second edition, the MIPS edition, or Harris and Harris's separate RISC-V design book.

The guide covers six chapters and appendices A–D: 148 numbered topics. [The authorized ebook contents](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) fixes the order; [Elsevier's first-edition companion](https://shop.elsevier.com/books/book-companion/9780128122754) identifies the download supplements, including appendices B–D. The notes use original labels, explanations, worked cases, and Q&A, not the book's text or exercises.

Open the [reading map](chapters/guide.md) or browse the [chapter files](chapters/). To use the full-text searchable reader from this directory:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open <http://127.0.0.1:8000/>. JavaScript renders the Markdown using pinned jsDelivr and cdnjs assets; offline readers can open the Markdown directly. No GitHub Pages deployment is assumed.

## Run both versions of each lab

```sh
python3 examples/python/rv32.py
python3 examples/python/cache.py --test -v
rustc --edition=2021 --test examples/rust/rv32.rs -o /tmp/cod-rv32-tests
/tmp/cod-rv32-tests
rustc --edition=2021 --test examples/rust/cache.rs -o /tmp/cod-cache-tests
/tmp/cod-cache-tests
```

Both labs are dependency-free. See the [lab guide](chapters/labs.md) for model limits, expected results, and a manual walkthrough.
