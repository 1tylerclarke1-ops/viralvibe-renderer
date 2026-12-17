# Viral Vibe story system

How Claude writes every Viral Vibe story. Built from the competitor stories Tyler shared
(structure only, never plots, names or lines) and from what our own posts have taught us.
`story_check.py` enforces the hard rules. This file covers the craft.

## House style from 17 Dec 2026: the original voice (overrides anything below that disagrees)
Tyler felt the page had drifted into copying competitors. Every new story goes back to:
- **UK setting.** British spelling and words (Mum, chemist, standing order, tea towel), pounds,
  UK procedures. Invented British towns only, never a real town or city. No HOA, trailers, dollars.
- **A British voice:** `bf_emma`, `bf_isabella`, `bm_george`, `bm_fable`. Not the last post's voice.
- **One clear conflict** that fits in a sentence. No mashed-up premises.
- **Short, specific title:** one line, about 8 to 14 words, 80 characters at most. Never two or three sentences.
- **No repeated ideas.** Read the titles in `vibe/posted/` and `vibe/queue/` first. No more
  "silent stranger at Number X" stories.
- **Model story:** `2026-12-17-red-diary`, approved by Tyler. Copy its tone (calm, dry, specific),
  never its plot, its objects or its "reads the numbers out at dinner" ending.

### Set a `backdrop` that fits the story
Never leave it to chance (a random pick put a US diner behind an English kitchen). Don't repeat the
last few posts' `backdrop_used`. Base: `https://media.base44.com/images/public/6afeea6a6761ba7b66036922/`
- Laundrette interior: `ddeeeb89a_ChatGPT_Image_Nov_19__2026__03_11_46_PM-1.png`
- Cafe table: `9752322c1_ChatGPT_Image_Nov_19__2026__03_11_47_PM-2.png`
- Train window seat: `cb786b4a5_ChatGPT_Image_Nov_19__2026__03_11_47_PM-3.png`
- Reading nook: `db059a5da_ChatGPT_Image_Nov_19__2026__03_11_48_PM-4.png`
- Bedroom at night: `dfe90421b_generated_image.png`
- Night bookshop: `2aeb93bb2_generated_image.png`
- Midnight kitchen: `71fe610d8_generated_image.png`
- Attic skylight: `182473ce6_generated_image.png`
- Night bus: `48c9fc799_generated_image.png`
- Rooftop greenhouse: `cb7fa9c40_generated_image.png`
- Bakery after closing: `0022e8073_generated_image.png`
- Desk at night: `cf67aacdb_generated_image.png`
- Station waiting room: `0fe6fd0c0_generated_image.png`
- Antique shop window: `5790be81e_generated_image.png`
- Fireplace living room: `7739ef227_generated_image.png`
- Library reading room: `c88e7ad50_generated_image.png`
- Vintage caravan: `2ffedd6b2_generated_image.png`
- Corner shop aisle: `78b1e0821_generated_image.png`

## Hard rules (the checker refuses the story otherwise)
- `narrator` is `male` or `female`, and the voice matches it. A woman's name for the
  narrator means a female voice (`af_...`), a man's name means a male voice (`am_...`).
  Set `voice` explicitly and pick one that isn't the last post's voice.
- `names` lists every named person and pet. No name may appear in any other queued or
  posted story, or in `reserved_names` in config.json (competitors' characters).
  Choose names that are distinctive but normal for a British town (Ros, Gwen, Bethan, Keith). Avoid the overused AI names: Sarah, Emily, Jake, Mike, Karen, Chad, Brittany.
- About 2,900 words (2,400–3,400), hook plus 24–32 beats. At voice speed 1.15 that is about 14 minutes.
- `refrain`: the villain's exact line, 3–8 words. It must appear at least 5 times in the story.
- `proof`: the proof / symbol object's name, 1–4 words, named at least 5 times.
- `twist`: one sentence saying which of our own twists this story uses (see "Our own tone and twists").
  (`refrain`, `proof` and `twist` are not needed for heartwarming stories.)
- Never ask for likes, follows or subscribes. No "part 2". Every story has a closed ending.
- The title is specific: who, what, the number, and the turn. Never "so I started digging".

## The three proof reads and the maths list
Every story goes through `vibe/REVIEW.md` (the Base44 editor pass and story check, ported,
plus our real-life & numbers pass), written up in `vibe/reviews/<id>.md`. Every figure goes
in the story's `maths` list as a sum the checker works out. `twist_type` is one of
`twist_types` in config.json and can't repeat the last 2 posts or another queued story.
No real towns or cities (config `real_places`): invented American towns, US states are fine.

## Genre and shape: two layers of variety
- **Genre** is the subject: who and where (the 8 genres: family & money, partners & weddings,
  military & veterans, neighbours, work, parents/kids/school, strangers in public, housing).
- **Shape** is the conflict, meaning what kind of wrong drives the story (`shapes` in config.json):
  `false_accusation`, `favouritism`, `takes_advantage`, `stolen_credit`, `entitled_demand`,
  `cold_rule`, `scam_or_impostor`, and `quiet_kindness` for heartwarming stories.
- Every story has one of each. The posting run never repeats a genre twice in a row and, where
  the queue allows, never repeats a shape twice in a row either.
- When writing, pick a pair not used recently, and mix them up so a shape doesn't always sit
  in the same genre. Examples:
  - favouritism at **work** (the boss's nephew gets the promotion);
  - stolen_credit among **neighbours** (the garden prize);
  - entitled_demand at a **wedding**;
  - cold_rule in **housing** (a landlord's "policy");
  - takes_advantage among **veterans** (a "buddy" borrowing against the VA loan);
  - scam_or_impostor in **family & money**.
- The family-revenge pattern from the competitors is one shape among eight. It must never
  become the whole page.

## The long-form skeleton (about 14 minutes)
Our 14-step skeleton plus the long-form machinery the big Starter Stories reels use
(studied 8 Dec 2026, structure only). Percentages are of the story's words.

1. **Hook = title line (40–60 words, spoken first).** The whole injustice in one breath:
   who, the villain's line in quotes, one hard number, and a promised turn.
2. **Open inside the wrong (0–8%).** Beat 1 is the confrontation, not backstory. The
   `refrain` is said within the first 4 sentences, and the narrator answers in one short
   line. Fold "who I am" (name, age, job, town) into this scene in a sentence or two.
3. **Plant the proof (by 10%).** The `proof` detail that will later save the narrator.
   End it with "Remember that."
4. **Rounds (10–30%).** 3–5 escalating rounds, signposted by days or dates ("Monday…",
   "By Thursday…"). Each round: the villain's demand, the refrain obeyed to the letter or
   thrown back, then a public consequence. Use small concrete pairs to show the imbalance.
5. **The enabler believes it.** A partner, parent or boss picks the easy answer. Say why.
6. **The counter-attack (30–45%).** "I thought the worst was over. I was wrong." The
   villain reframes the victim and makes it formal: a real deadline, real procedure.
7. **Ally + building the case (45–55%).** A confidant helps. The narrator stays calm and
   organised and names the proof every time it appears.
8. **The recap (about 55%).** The narrator tells the whole story so far to someone with
   power, in 120–200 words. People who scrolled in late catch up here.
9. **Our twist (55–70%).** The thing the formula doesn't predict (see below). Stakes rise.
10. **The temptation (70–78%).** The villain offers a deal or turns sweet. The narrator
    nearly accepts; an ally or a planted detail shows why not.
11. **The public reveal (78–92%).** A family or formal setting. The villain's rehearsed
    version, then the proof side by side, then someone quotes the refrain back, then an
    ally switches sides ("that's not okay"), then the villain's last speech
    (reasonable-sounding and self-justifying).
12. **The knockout line.** Short and quiet, from the narrator or, even better, a child.
13. **Consequences that add up.** Exact figures. Fair rather than gleeful.
14. **The closing image (last 2–3 sentences).** The proof / symbol object, now meaning
    something new. End on the image. Never on a moral.

## Repetition that holds a long video
- Refrain 5–10 times. Proof named 5–10 times. Day or date signposts every few beats.
- One recap at about 55%. The climax quotes the opening line back.
- Every repeat lands in a new situation and means a little more. Never paste the same
  sentence twice.

## Our own tone and twists (what makes it Viral Vibe, not a copy)
- **Tone:** a calm, dry, organised narrator, warm about the people who help, never
  gleeful or cruel. Real-life logic first. Short sentences, but full scenes, not summary.
- **Every revenge story needs ONE twist of our own.** Pick one and write it in `twist`:
  - the "Remember that." detail pays off in a way nobody saw coming;
  - an earlier kindness by the narrator comes back as the key (our heartwarming DNA);
  - the ally who switches sides is the villain's own partner, child or parent;
  - a status flip the viewer learns before the villain does;
  - the villain's backstory explains them without excusing them.
- **Their machinery is fine; their props are not.** Never use "know your place", an
  "I hope you're happy" exit line, a file-metadata reveal, a donuts peace offering, or an
  HR escort with a cardboard box as the ending.

## The symbol object (the most reliable pattern)
Every strong competitor story carries one physical object through the whole story:
car keys, a circled calendar, a child's folded drawing, tack holes painted over. Introduce
it early, let it change meaning in the middle, and close on it. Pick the object first.

## Villain tactics that drive comments
- Calm, kind-sounding control ("I'm giving you a way out").
- Reframing the victim as the problem (behaviour, jealousy, instability).
- Using a performance (tears, a torn shirt, a "concerned grandmother" phone call).
- Turning other relatives into messengers ("Mom thinks Benny needs help").
- A backstory that explains them without excusing them (thrown out at 17 with $200).
  The narrator acknowledges it and still holds the line: "Find a counsellor. I'm not the
  person to unpack your childhood while I deal with what you did to ours."

## Real-life logic checklist (do this before committing)
- Every date, time, amount and age adds up. Recount the money at the end.
- Nobody "secretly" hides something a relative would obviously know.
- Procedures are realistic (who can file a report, what a pawn shop or bank can share).
- Everyone who would naturally notice something does notice it, or there's a reason they don't.
- The narrator is never a pushover and never cruel.

## Heartwarming stories (every ~36 hours)
Same length (about 2,900 words). Use the day signposts and the recap, but no refrain, no
rounds, no temptation and no revenge climax. The "wrong" is a hardship, not a villain. Kindness shown in scenes and
going both ways, no grudges or estranged family, and a memorable final gesture using the
symbol object.

## Competitor references (in the claude.ai project)
- Car keys / boyfriend (Starter Stories, 6.8k likes, 210 comments): reasonable villain, clock times.
- Blizzard / false accusation (FyrasStories, 716 likes, 696 saves): planted alibi, court payback.
- Circled calendar / Lenora (Starter Stories, 7.8k likes, 313 comments, 3.1k saves): cold "independence" parent, the narrator takes the kids' side, villain backstory.
- Folded drawing / grandmother (Starter Stories, 12k likes, 253 comments, 4.4k saves): favouritism, child's knockout line, birthday-dinner reveal, symbol object.
