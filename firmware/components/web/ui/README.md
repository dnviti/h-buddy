# H-Buddy web interface

A single page served by the board. No dependencies and no external resources: it also works in the portal without internet.

| Folder | Contents |
|---|---|
| `src/` | `index.html`, styles and script; joined in name order |
| `generated/` | `page.html.gz` and `page.h`: written by the script, never edited by hand |
| `tools/` | build, fake board, browser tests |

`FIELDS.md` lists the API fields that the page reads and writes.

## Editing and testing

```sh
python3 tools/fake_server.py 8088 home   # http://127.0.0.1:8088, password test1234
python3 tools/build.py                   # regenerates the files; stops above 60,000 bytes
node tools/test_browser.mjs /tmp/shots   # real Chrome: paths, states, 4 widths, 2 themes, 200% text
```

The fake server reads the sources again at every load. The list of scenes is at the top of its file.
The tests take about five minutes; with `paths` or `screens` as second argument only that part runs.

## Including it in the firmware

1. In `components/web/CMakeLists.txt`: `EMBED_FILES "ui/generated/page.html.gz"`.
2. Symbols: `_binary_page_html_gz_start` and `_binary_page_html_gz_end`.
3. Serve it on `/`, and in the portal for unknown paths, with the constants in `generated/page.h`: `PAGE_TYPE`, `PAGE_ENCODING`, `PAGE_CSP`, `PAGE_ETAG`.
4. File and header must be taken **together**: the CSP contains the hashes of that style and that script.

`python3 tools/build.py --check` fails if the generated files do not match the sources: it can be added to the build.

## Rules to keep

- No `style` or `onclick` attributes in the HTML: the CSP blocks them. From the script use `element.style`.
- Text that comes from the board is inserted only as text, never as HTML.
- In `.js` files comments sit on their own lines, and no text wraps inside backquotes: the script strips indentation and comments.

Font: Zen Maru Gothic, cut down to the characters needed, SIL Open Font License (`src/OFL.txt`).
