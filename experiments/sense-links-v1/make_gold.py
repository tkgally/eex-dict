#!/usr/bin/env python3
"""make_gold.py -- the answer key, labelled by hand before any model was asked.

Each line: item number, the best target, then other targets that would also show a learner
the right meaning.  Writes gold.json and checks that every target is one of the item's options."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import link_senses, link_words  # noqa: E402

KEY = """
1 be-v#3|2 weekend-n#1|3 make-v#3|4 two-num#1|5 have-v#1|6 check-v#1|7 hand-in-phrv#1|8 test-n#1|9 be-v#1|10 late-adj#1
11 you-pron#1|12 dog-n#1|13 child-n#1|14 always-adv#2 always-adv#1|15 we-pron#1|16 be-v#1|17 be-v#1|18 he-pron#1|19 cold-n#2|20 thing-n#2
21 do-v#1|22 all-det#2|23 accident-n#1|24 today-adv#1|25 go-v#7|26 her-pron#1|27 job-n#1|28 need-v#3|29 more-det#1|30 after-prep#1
31 need-v#1|32 what-pron#2|33 spend-v#1|34 six-num#1|35 people-n#1 person-n#1|36 she-pron#1|37 she-pron#1|38 run-v#3|39 my-det#1|40 your-det#1
41 carpet-n~sweep-something-under-the-carpet under-prep#1|42 none|43 none out-adv#1 out-adv#1a|44 carpet-n~the-red-carpet red-adj#1|45 treatment-n#2
46 room-n#1|47 bedroom-n#1|48 path-n#1|49 museum-n#1|50 charge-n~free-of-charge free-adj#1 free-adv#1|51 old-adj#2|52 child-n#1|53 hotel-n#1|54 deny-v#1
55 phone-n#1|56 these-det#1|57 church-n~church-and-state state-n#5|58 old-adj#2|59 ring-v#1|60 go-v#1a|61 i-pron#1|62 morning-n#1|63 he-pron#1
64 there-adv#2|65 she-pron#1|66 me-pron#1|67 my-det#1|68 team-n#1|69 shake-v#3|70 back-adv#1|71 say-v#2 say-v#1|72 be-aux#2|73 two-num#1
74 wall-n#1 wall-n#2|75 you-pron#1 you-pron#2|76 write-v#2 write-v#4 writing-n#1|77 length-n#1|78 ruler-n#1|79 straight-adj#1|80 point-n#5
81 stay-v#3|82 wool-n#2|83 give-v#5 give-v#3|84 me-pron#1|85 that-det#1|86 color-n#1|87 make-v#4|88 she-pron#1|89 think-v#2|90 what-pron#2 what-pron#1
91 application-n#1|92 crowd-n~stand-out-from-the-crowd stand-out-phrv#1 stand-out-phrv#2|93 outside-prep#1|94 i-pron#1|95 my-det#1|96 bad-adj#4 bad-adj#2
97 you-pron#1|98 take-out-phrv#1 take-v#3|99 out-prep#2|100 shrink-v#1|101 kitchen-n#1|102 hair-n#1|103 hand-n#1|104 work-v#3 working-adj#3
105 new-adj#1 new-adj#3|106 chapter-n#1|107 this-det#1|108 first-adv#3|109 novel-n#1|110 money-n#1|111 fifty-num#1|112 leather-n#1|113 chair-n#1
114 be-v#3|115 there-adv#2|116 milk-n#1|117 breakfast-n#1|118 save-v#2|119 new-adj#1 new-adj#2|120 there-adv#2|121 last-adj#2|122 committee-n#1
123 monday-n#1|124 make-v#2|125 some-det#1|126 power-n#2 power-n#3 power-n#1|127 room-n#1|128 hotel-n#1|129 week-n#1|130 every-det#2 every-det#1
131 less-det#1|132 need-v#2|133 day-n#1|134 whole-adj#1|135 their-det#2|136 care-n#2|137 kid-n#1|138 bring-v#1|139 their-det#1|140 year-n#1 year-n#2
141 company-n#1|142 trade-n#1 trade-n#2|143 spring-n#1|144 hundred-num#2|145 none|146 be-v#1 be-aux#2|147 hard-adj#1|148 water-n#3 water-n#1
149 quick-adj#1|150 be-v#1|151 bus-n#1|152 doorway-n#1|153 our-det#1|154 finally-adv#1|155 begin-v#1|156 work-n#1|157 some-det#1|158 summer-n#1
159 other-det#1|160 be-v#1|161 i-pron#1|162 homework-n#1|163 tell-v#1|164 you-pron#1|165 bus-n#1|166 they-pron#1|167 weather-n#1|168 would-modal#2
169 edge-n#1|170 meet-v#1|171 final-adj#1|172 hold-v#4|173 town-n#3|174 son-n#1|175 big-adj#1 big-adj#2|176 who-pron#1|177 begin-v#1|178 play-v#1
179 morning-n~morning-noon-and-night night-n#1|180 phone-n#1|181 early-adv#1|182 work-v#1|183 until-prep#1a|184 oclock-adv#1|185 our-det#1
186 closed-adj#2 close-v#2|187 cancel-v#1 canceled-adj#1|188 need-v#1|189 least-det~at-least|190 give-v#3 none|191 may-n#1|192 none good-adj#1 good-adj#3
193 strong-adj#4 none|194 story-n#3|195 be-v#2 be-v#1|196 last-adj#2|197 night-n#2 night-n#1|198 price-n#1|199 work-v#1|200 bank-n#1|201 strong-adj#5
202 weekend-n#1|203 much-det#1|204 little-det#1|205 enter-v#1|206 slow-down-phrv#1|207 before-conj#1|208 replace-v#2|209 always-adv#1
210 you-pron#2 you-pron#1|211 our-det#1|212 until-conj#1|213 politician-n#1|214 plan-n#1|215 my-det#1|216 he-pron#1|217 hill-n#1|218 my-det#1
219 value-n#1|220 after-prep#1|221 village-n#1|222 hill-n#1|223 could-modal#3|224 say-v#2 say-v#1|225 car-n#1|226 go-v#1|227 past-prep#1|228 bus-n#1
229 there-adv#2|230 any-det#1|231 bridge-n#1|232 have-aux#1|233 we-pron#1|234 winter-n#1|235 under-prep#1|236 long-adj#2|237 all-det#1|238 name-n#1
239 everyone-pron#1|240 up-adv~up-to|241 i-pron#1|242 sleep-v#1|243 win-v#2|244 fair-n#1|245 entrance-n#1|246 old-adj#2|247 sleep-v#1|248 nose-n#1
249 that-conj#1|250 your-det#1|251 exactly-adv#1|252 result-n#2|253 be-aux#1|254 know-v#1|255 night-n#1 night-n#2|256 these-det#1|257 cut-v#4
258 practice-v#1|259 throw-v#1|260 old-adj#1|261 easy-adj#3|262 who-pron#1|263 book-n#2 book-n#1|264 family-n#1|265 argue-v#1 argue-v#2
266 say-v#1 say-v#2|267 my-det#1|268 when-conj#1|269 be-aux#2|270 write-v#2 write-v#4|271 mean-v#2|272 native-adj#1|273 learner-n#1|274 be-aux#2
275 catch-v#2|276 soldier-n#1|277 his-det#1|278 low-adj#3|279 read-v#1|280 print-n#1 none|281 use-n~its-no-use no-det#1|282 i-pron#1|283 their-det#1
284 allow-v#1 allowed-adj#1|285 any-det#1|286 away-adv#3|287 he-pron#1|288 left-adj#1|289 new-adj#2 new-adj#1|290 apartment-n#1|291 you-pron#1
292 very-adv~very-much much-adv#1 much-adv#3|293 want-v#2|294 here-adv#1|295 test-n#1|296 day-n#1|297 we-pron#1|298 have-v#2a have-v#2|299 aunt-n#1
300 president-n#1|301 day-n#1|302 much-pron#1|303 cost-v#1|304 over-prep#5|305 you-pron#1|306 my-det#1|307 last-adj#2|308 i-pron#1|309 him-pron#1
310 across-prep#1|311 month-n#1 month-n#2|312 condition-n#1 condition-n#4|313 first-num#1|314 none|315 give-v#5|316 get-v#1|317 morning-n#1
318 sadness-n#1|319 phone-n#1|320 natural-adj#4 natural-adj#1
"""


def main():
    linker = link_senses.SenseLinker(link_words.published_entries())
    items = json.load(open(HERE / "sample.json"))["items"]
    key = {}
    for cell in KEY.replace("\n", "|").split("|"):
        if cell.strip():
            n, *targets = cell.split()
            key[int(n)] = targets
    assert sorted(key) == list(range(1, len(items) + 1))
    out = []
    for n, it in enumerate(items, 1):
        text = dict(link_senses.example_items(linker.by_slug[it["slug"]]))[it["path"]]
        w = next(w for w in linker.words(text, it["slug"]) if w["start"] == it["start"])
        ids = {o["id"] for o in w["options"]} | {"none"}
        assert set(key[n]) <= ids, (n, key[n], sorted(ids))
        out.append({"n": n, **it, "text": link_senses.plain(text), "best": key[n][0], "also": key[n][1:],
                    "entries": w["slugs"], "options": len(w["options"])})
    with open(HERE / "gold.json", "w") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(len(out), "items;", sum(o["best"] == "none" for o in out), "none;", sum(bool(o["also"]) for o in out), "with alternatives")


main()
