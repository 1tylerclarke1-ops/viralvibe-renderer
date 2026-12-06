# Viral Vibe Stories without Base44

`vibe_post.py` (run by `.github/workflows/vibe-post.yml`) takes the next story from
`vibe/queue/`, narrates it with the free Kokoro voices, renders it with `render.py`'s
layout and posts it to the Page with its cover, a 45-second video Story and the
Page's own comment. Posted stories move to `vibe/posted/`, failed ones to `vibe/failed/`.

- Slots, hashtags, voices and background pictures: `vibe/config.json`.
- Scheduled posting only happens when the repo variable `VIBE_POSTING` is `true`.
- Needs the repo secret `FB_PAGE_TOKEN` (a never-expiring Page token from Tyler's own
  Meta app with pages_show_list, pages_read_engagement, pages_manage_posts,
  pages_manage_engagement, pages_read_user_content).
- Optional: put the Page logo at `vibe/logo.png`; otherwise the Page picture is used.

## Story file (`vibe/queue/<id>.json`)
`id`, `title`, `trope_label`, `genre` (family_money, relationships, military_veterans,
neighbours, workplace, parents_kids, strangers_public, housing), `heartwarming`,
`post_asap`, `caption` (the question posted as the Page comment), `hook`, `beats`
(list of paragraphs), `shape` (one of `shapes` in config.json), `narrator` (`male` or `female`), `names` (every named character),
optional `voice` (must match the narrator's gender) and `backdrop`.

Before committing a story, run `python vibe/story_check.py`. The posting script runs the
same check and skips any story that fails it (wrong-gender voice, a reused or competitor
name, wrong length, asks for likes/follows, vague title). How to write a story:
`vibe/STORY_SYSTEM.md`.
