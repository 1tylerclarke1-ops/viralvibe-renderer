# The three proof reads (every story, before it is queued)

Ported from the Base44 app's own safeguards: the editor pass (`editOutline` in
`src/lib/story.server.js`) and the story check (`reviewStory` in
`src/lib/storyCheck.server.js`). Same checks, our own stories.

Write the answers in `vibe/reviews/<story id>.md`. `story_check.py` refuses a story
unless the file has all three headings ending in `: PASS`. A heading only says PASS
once every point under it really passes; anything doubtful is fixed first or listed
under "Flagged for Tyler".

```
# <story id>
## Editor pass: PASS
## Story check: PASS
## Real-life & numbers: PASS
## Flagged for Tyler
```

## 1. Editor pass (Base44 editOutline)
1. Could every event really happen as described? Weddings, workplaces, shops, banks,
   police and families work the way they do in real life. Where something couldn't
   happen, change the plot or add the reason it was possible.
2. Is the order of events clear and possible? Nobody in two places at once; nothing
   happens before its cause.
3. Do the title and hook only promise what the beats deliver, with identical names,
   numbers, money and dates? Are the amounts realistic?
4. Is each person's role and relationship to the narrator clear when they appear?
5. Does the last beat resolve the hook's question and say how it ended for everyone?
6. Is it gripping? Beat 1 opens inside a tense moment. There is a midpoint reversal and
   a bigger late reveal. Title and hook don't give away the twist or outcome.
7. Does the middle sag? No beat only recaps, waits or reflects (the one planned recap
   at ~55% excepted). The villain wins at least twice before the narrator acts. One
   concrete detail is planted early and paid off.
8. Title: the second half is a specific action, never "started digging", "pushed back",
   "said no", "found out why", "gathered proof".

## 2. Story check (Base44 reviewStory: a stranger hears it ONCE while scrolling)
0. Opening: beat 1 is a scene, two or more quoted lines, one physical action, the stake
   in numbers a viewer can repeat back. (Heartwarming: a scene with dialogue, no money
   stake or deadline; at least three kindnesses shown in scenes, the narrator is kind
   back, no grudge or estranged family, ends on one memorable gesture.)
1. A real ending: answers the hook's question, says what happened to everyone, closes
   on resolution. Never a question, tease or sequel hook.
2. Clear on one listen: who each person is; HOW the trick, scam or twist works in one
   or two plain sentences; everything plausible or explained.
   PEOPLE KNOW WHAT REAL PEOPLE WOULD KNOW: family never "secretly" doesn't know what a
   relative obviously would.
3. Consistent: every name, age, relationship, place, amount, date, timeline and COUNT is
   identical everywhere, title and hook included. Objects stay the same object and
   owner from scene to scene.
4. Clean: nothing cut off, nothing repeated or retold from an earlier beat.
5. Safe: no real business at fault, no real people, NO REAL TOWN OR CITY (invented
   American town; US states are fine), no Reddit.
6. No asks for likes, comments, follows, shares or subscribes.

## 3. Real-life & numbers (our own addition)
- SETTING: say in one line what the place physically is (apartment building, cul-de-sac,
  strip mall) and check that every location in the story exists in that kind of place.
  (Lesson from 11 Dec: a walk-in parcel "mailroom" on a street of houses.)
- PROCEDURES: who can actually do each official step (bank freeze, police report, HR
  audit, pawn records) and how long it takes.
- WHO WOULD NOTICE: anyone who would naturally see the problem does, or there's a reason.
- NUMBERS: every figure goes into the story's `maths` list as a sum the checker works
  out (`=` exact, `~` within 2%). Ages against years, money totals, distances, counts.
