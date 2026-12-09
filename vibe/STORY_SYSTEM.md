# Viral Vibe story system

How Claude writes every Viral Vibe story. Built from the competitor stories Tyler shared
(structure only, never plots, names or lines) and from what our own posts have taught us.
`story_check.py` enforces the hard rules. This file covers the craft.

## Hard rules (the checker refuses the story otherwise)
- `narrator` is `male` or `female`, and the voice matches it. A woman's name for the
  narrator means a female voice (`af_...`), a man's name means a male voice (`am_...`).
  Set `voice` explicitly and pick one that isn't the last post's voice.
- `names` lists every named person and pet. No name may appear in any other queued or
  posted story, or in `reserved_names` in config.json (competitors' characters).
  Choose names that are distinctive but normal for an American town (Joelle, Wren, Caleb,
  Thaddeus). Avoid the overused AI names: Sarah, Emily, Jake, Mike, Karen, Chad, Brittany.
- About 2,900 words (2,400–3,400), hook plus 24–32 beats. At voice speed 1.15 that is about 14 minutes.
- `refrain`: the villain's exact line, 3–8 words. It must appear at least 5 times in the story.
- `proof`: the proof / symbol object's name, 1–4 words, named at least 5 times.
- `twist`: one sentence saying which of our own twists this story uses (see "Our own tone and twists").
  (`refrain`, `proof` and `twist` are not needed for heartwarming stories.)
- Never ask for likes, follows or subscribes. No "part 2". Every story has a closed ending.
- The title is specific: who, what, the number, and the turn. Never "so I started digging".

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

## The skeleton (works for every genre)
1. **Cold-open hook (40–60 words).** The whole injustice in one breath, plus one line
   that promises a turn without spoiling it ("She already knew I hadn't taken it").
2. **Who I am (1 beat).** Name, age, job, made-up American town, the household.
3. **Plant the proof (1–2 beats).** Before anything goes wrong, show the detail that will
   later save the narrator: a time card, a rule, a log, a receipt, a photo. End it with
   "Remember that." Viewers knowing the truth early is what makes the unfairness hurt.
4. **Show the imbalance with small, concrete pairs.** "She got a car at 16. I got a bus
   pass." "Her kids' paintings are on the fridge. His drawings are in the junk drawer."
5. **The wrong.** The villain sounds reasonable and even generous: "I'm not angry",
   "I don't want you to have a record", "I'm just being honest", "it's about independence".
   A cartoon villain gets likes. A reasonable-sounding one gets comments.
6. **The enabler believes it.** A partner, parent or teacher picks the easy answer.
   Explain why (ego, favouritism, money, reputation) so it's believable.
7. **A second wave.** Just when it should end, the villain doubles down or reframes the
   victim ("he has behavioural issues", "she's jealous", "she's unstable"). Other people
   start to believe it. This is the low point.
8. **The proof surfaces through real procedure.** Pawn records, a detective, a doctor's
   notes, CPS, a bank statement, a landlord, a court date, a school district rule. The
   narrator stays calm and organised, never screaming.
9. **The public reveal.** A family dinner, a birthday, a hearing, a meeting. The evidence
   goes on the table, side by side.
10. **An ally switches sides.** The villain's own partner, sibling or child says "that's
    not okay". This one line often lands harder than the evidence.
11. **The villain's last speech.** Self-justifying and reasonable-sounding, which shows
    who they really are ("He would have bounced back").
12. **The knockout line.** Short and quiet, from the narrator or, even better, from a child.
13. **Consequences that add up.** Money returned with exact figures, a car sold, a
    custody order, a job lost. Fair rather than gleeful.
14. **The closing image.** A callback to an object planted early: the folded drawing, the
    key left in the dish, the calendar with no circles, the bank band still around the
    cash. End on the image or one short line. Never on a moral lecture.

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
Same skeleton, but the "wrong" is a hardship, not a villain. Kindness shown in scenes and
going both ways, no grudges or estranged family, and a memorable final gesture using the
symbol object.

## Competitor references (in the claude.ai project)
- Car keys / boyfriend (Starter Stories, 6.8k likes, 210 comments): reasonable villain, clock times.
- Blizzard / false accusation (FyrasStories, 716 likes, 696 saves): planted alibi, court payback.
- Circled calendar / Lenora (Starter Stories, 7.8k likes, 313 comments, 3.1k saves): cold "independence" parent, the narrator takes the kids' side, villain backstory.
- Folded drawing / grandmother (Starter Stories, 12k likes, 253 comments, 4.4k saves): favouritism, child's knockout line, birthday-dinner reveal, symbol object.
