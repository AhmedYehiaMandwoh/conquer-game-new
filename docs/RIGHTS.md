# الحقوق: كل حاجة في اللعبة جاية منين

آخر مراجعة: 2027-01-01. دي مراجعة للملفات والرخص المكتوبة جنبها، مش رأي محامي. قبل البيع لازم محامي يبص عليها.

**القاعدة:** ولا ملف يدخل اللعبة قبل ما يتكتب هنا بمصدره ورخصته. اللي رخصته مش واضحة ما يتنشرش.

## لازم يتحل قبل أي نشر أو بيع
| # | الحاجة | المشكلة | الحل |
|---|---|---|---|
| 1 | اسم اللعبة الجديد **Windborne Duel** (اختاره أحمد بدل Last Banner، لأن The Last Banner موجودة على Steam: https://store.steampowered.com/app/4867870) | مفيش لعبة بالاسم كامل في البحث. بس كلمة Windborne لوحدها اسم لعبتين: واحدة اتلغت 2015، وواحدة صغيرة على Steam من 2026 (https://store.steampowered.com/app/4947380/Windborne/) | قبل البيع: بحث في سجل العلامات التجارية (WIPO وUSPTO) |
| 2 | اسم المدينة **Twin City** | ده اسم المدينة الرئيسية في Conquer Online | اسم جديد للمدينة في الشاشة والخريطة |
| 3 | صورة شاشة الدخول `login.jpg`، وصورة المدينة والـHUD `twin_city_concept.png` | أحمد قال إن صوره معمولة بـGemini (2027-01-01). الصورتين دول محتاجين تأكيد إنهم منهم | أحمد يأكد |
| 4 | صورة الوقفة القديمة `hero_apose.png` | عدّلها Meshy بالخطة المجانية | **اتحل:** مش هتدخل اللعبة. الشخصية بتتبني من 3 صور عملها أحمد بـGemini يوم 2027-01-01، في `prototype3d/ref/own/` |
| 5 | البطل الجديد بالدرع ومن غيره، والعصاية (`prototype3d/assets/hero3`) | أحمد عملهم على موقع Tripo من صوره يوم 2027-01-02. حقوق البيع في Tripo مربوطة بنوع الاشتراك، ولسه ما شفناش إثبات إن الموديلات دي اتعملت وهو مشترك بفلوس، ولا إنها خاصة مش للمشاركة | أحمد يحتفظ بفاتورة الاشتراك وصورة لصفحة كل موديل، ونقرا شروط Tripo قبل البيع |

صورتين من بند 3 (`docs/concept/login.jpg` و`twin_city_concept.png`) موجودين على GitHub، والمستودع مفتوح للناس.

## معمول بـGemini
صورة الـMonkey King الأصلية وصورة ماب الحرب عملهم أحمد بـGemini. ملف `hero.webp` الأصلي جواه ختم C2PA من Google بيقول إنه معمول بـAI، فلازم نحتفظ بيه زي ما هو. شروط Google للمطورين بتقول إنها ما بتطالبش بملكية المحتوى ده، وممكن تطلّع حاجة شبهه لغيرنا: https://ai.google.dev/gemini-api/terms . شروط تطبيق Gemini العادي لازم تتقرا قبل البيع. في بلاد زي أمريكا الصورة اللي عملها AI لوحده ممكن ما يكونش ليها حماية حقوق نشر، فقوة حقنا في الشغل اللي اتبنى فوقها: المجسمات واللعبة.

## سليم حسب الرخصة المكتوبة
| الحاجة | المصدر | الرخصة |
|---|---|---|
| الأجسام والجلد والشعر ولبس الناس | MakeHuman، حزم CC0 | CC0 |
| حركات المشي والقتال | Quaternius | CC0 |
| خامات الحجر والخشب والعشب | Poly Haven | CC0 |
| الحيوانات، الموسيقى، الأصوات | OpenGameArt، الروابط في `CREDITS.md` | CC0 |
| الـMonkey King القديم (`assets/hero2`، مش مستخدم دلوقتي) | 3 صور عملها أحمد بـGemini، اتحولت بـTripoSG على جهازنا. الإيدين وأوزان العضم من MakeHuman | بتاعنا فوق صور Gemini؛ MakeHuman CC0 |
| هيكل حركات البطل | نفس هيكل وحركات Quaternius، والتفادي والشقلبة معمولين بالكود في `prototype3d/tools/hero3/moves.py` | CC0 والباقي بتاعنا |
| المباني والشجر والسفينة والأيقونات | معمولين بسكربتات `tools/` و`prototype3d/tools/` | بتاعتنا |
| ماب Bellfall: الأرض والبيوت والجرس | `prototype3d/tools/export_war.py` و`war_map2.py` | بتاعتنا، والخامات من Poly Haven CC0 |
| أشكال اللوت اللي على الأرض | مرسومة بالكود في `prototype3d/tools/export_loot.py` | بتاعتنا |
| صندوق اللاعب الميت، وصندوق الدروب وفانوسه | مرسومين بالكود في نفس الملف | بتاعتنا |
| الدخان الأحمر وعمود النور | `shaders/war_smoke.gdshader` و`war_beam.gdshader` | بتاعتنا |
| النار والجمر عند السندان | `shaders/war_flame.gdshader` و`war_coals.gdshader` | بتاعتنا |
| ستارة الدايرة ولون الشاشة براها | `shaders/war_ring.gdshader` و`war_outside.gdshader` | بتاعتنا |
| السباحة: الحركة والدواير على المية وصوتها `stroke.wav` و`plunge.wav` | `prototype3d/swim.gd` و`shaders/war_ripple.gdshader` و`prototype3d/tools/swim_sounds.py` | بتاعتنا |
| ساحة الرنين: الشكل والشوكة والألواح وصوتها `chime.wav` و`fork.wav` | `prototype3d/war_court.gd` و`prototype3d/tools/court_sounds.py` و`prototype3d/tools/war_wider.py` | بتاعتنا |
| ضربات القرد الست ونار العصاية | `assets/hero3/blows.glb` و`shaders/fire.gdshader` و`prototype3d/blaze.gd` و`assets/fire/noise.png`، كلهم من `prototype3d/tools/blows/` | بتاعتنا. طريقة القتال اتدرست من فيديوهات، ومن غير ما ناخد حركة ولا مجسم ولا صورة |
| المهارات والزحف وتكسير الأرض وصوت الجو | حركات `tools/blows/skills.py` و`crawl.py`، الشقوق والجمر وصوت الخبطة `tools/blows/quake.py`، التراب `shaders/dust.gdshader`، وكل `assets/air` من `tools/air_sounds.py` | بتاعتنا |
| سيف Bellguard وسيف Cloudrift: الشكل والخامات والضربات | `assets/arms` من `prototype3d/tools/arms/swords.py` و`sword_moves.py` | بتاعتنا |
| عباية الفوز الكحلي وشاشة الفوز | `assets/win/cape.png` من `prototype3d/tools/win/cape.py`، و`war_win.gd` و`shaders/cape.gdshader` | بتاعتنا |
| النطة وحركة السقوط | `prototype3d/leap.gd` و`collapse.gd`، بالكود فوق أوضاع البطل | بتاعتنا |
| حبال التسلق | مفتولة بالكود في `prototype3d/climb.gd` | بتاعتنا |
| صوت الباب والإزاز والسندان ودقة الجرس `door.wav` و`glass.wav` و`anvil.wav` و`toll.wav` | متولدين بالكود من `prototype3d/tools/war_sounds.py` | بتاعنا |
| محرك اللعبة | Godot | MIT، لازم نص رخصته يتحط مع اللعبة |
| أدوات الصنع (مش بتتوزع مع اللعبة) | Blender، MPFB، TripoSG، gltfpack | TripoSG وgltfpack برخصة MIT |

قطعتين من MakeHuman (جوانتي `culturalibre_hero-heroine_gloves_1` ودقن `grinsegold_beard_sigmund_wip`) مكتوب جوه ملفهم AGPL3، مع إن الحزمة الرسمية بتقول CC0. الأأمن نبدّلهم في شخصيات المدينة.

## قواعد للتصميم
- Sun Wukong نفسه من رواية صينية قديمة، مفتوح للكل. شكله في أي لعبة أو فيلم حديث مش مفتوح، فما نقلدش واحد منهم.
- مجسم Meshy نفسه ما دخلش اللعبة. صوره مرجع للشكل بس.
- من Conquer Online وPUBG وBlack Myth: Wukong بناخد الإحساس والفكرة، مش الأسماء ولا الرسومات ولا الأصوات ولا الخرايط.
