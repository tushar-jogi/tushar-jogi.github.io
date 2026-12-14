# Blog posts

Each post is a Markdown file in this folder, named `<slug>.md`, plus an entry in `../posts.json`:

```json
{"slug": "my-first-post", "title": "My first post", "date": "2026-12-14",
 "summary": "One sentence shown on the blog page.", "tags": ["Phase-field"], "minutes": 5}
```

Write the body in Markdown. Math uses `$...$` inline and `$$...$$` for display equations (KaTeX).
Images go in `posts/img/` and are linked as `![Caption](posts/img/figure.png)`.
Add `"draft": true` to an entry to keep it off the site.
