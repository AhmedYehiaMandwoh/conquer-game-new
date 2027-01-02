# The hero now (2027-01-02)

Made from three files Ahmed downloaded from Tripo: the Monkey King in armour, the same in plain cloth (`default.glb`), and one that holds the staff. Everyone starts in plain cloth. What he wears decides how he looks: helmet, armour and boots show from level 1, feathers and cape come with level 3 (`WEAR` in `hero.gd`).

Order of the scripts in `tools/hero3/` (they work in a folder of their own beside the big files, `C:/Work/tripo` here):
1. `make.py` : both bodies on the old skeleton and its moves -> `out/hero.glb`, copied to `hero_raw.glb`
2. `seg.py`, `fit.py` : the closed fist of the third file, and our hand bent until it is the same -> `grip.json`
3. `wand.py` : its staff -> `wand.npz`, `staff_*.png`
4. `grip.py IN OUT` : staff and grip into every move
5. `moves.py IN OUT` : adds roll, rollback, dive, slipl, slipr

What follows is about the heroes before this one.

# الـ Monkey King الجديد: اللي اتغير وإزاي ترجع

المدينة وترتيبها والـHUD ما اتلمسوش في الشغل ده. اللعبة الأصلية (`client/` و`builds/windows`) ما اتلمستش خالص.

## الرجوع
في `main.gd` أول سطر: `const NEW_HERO := true`. لو بقى `false` بترجع الشخصية القديمة بعصايتها. ملفاتها لسه موجودة في `assets/who/`.

## الملفات
| الملف | بيعمل إيه |
|---|---|
| `hero.gd` | الشخصية، حركة القماش، ضل القدمين، والتوهج |
| `shaders/hero.gdshader` | شيدر واحد للجسم والعصا والقطع المتحركة |
| `assets/hero2/hero.glb` | المجسم والهيكل والحركات |
| `assets/hero2/hero_*.png` | خامة الجسم 4096 |
| `assets/hero2/staff_*.png` | خامة العصا 1024×4096 |
| `assets/hero2/soft_*.png` | العباءة والريش والديل والشعر 2048×1024 |
| `tools/ai/pieces.py`, `run.sh`, `close.py` | يقصّوا صور أحمد لقطع ويحوّلوها مجسمات |
| `tools/hero2.py`, `hero2_body.py`, `hero2_paint.py`, `soft_maps2.py` | التركيب والهيكل والحركات والألوان |
| `tools/hero2.sh 4096` | يبني الشخصية كلها ويصوّرها |
| `tools/ingame.sh` | يطلّع نسخة في `builds/city3d_new` ويشغّل كل الاختبارات |

## اللبس والقلع
9 قطع، كل واحدة لوحدها: `crown, plume, shoulder, chest, cape, bracer, belt, skirt, boot`. الجدول `WEAR` في `hero.gd` بيقول كل قطعة بتغطي إيه من القماش البسيط. الوش والشعر والديل ثابتين.
اللاعب بيقلع ويلبس من صف Clothes في شباك Character (زرار U)، واختياره بيتحفظ في `user://look.cfg`. الكود بيستعمل `Hero.dress("cape", false)`. ده شكل بس، ولسه مش مربوط بالمحل ولا بالسيرفر.

## الأرقام اللي بتتظبط (في `hero.gd`)
| الاسم | القيمة | المعنى |
|---|---|---|
| `rim` | 0.22 | النور على حواف الشخصية |
| `glow_idle` | 0 | توهج العصا في الخمول |
| `glow_fight` | 1.0 | توهجها وقت القتال |
| `contact` | 0.8 | قوة الضل تحت القدمين |
| `bump` | 1.0 | عمق النقوش |
| `cape` | stiffness 2.0, drag 0.6, gravity 1.5 | العباءة |
| `plume` | stiffness 2.6, drag 0.30 | الريش |
| `tail` | stiffness 1.7, drag 0.34, gravity 0.6 | الديل |

| `WIND`, `GUST` | 0.65, 2.2 | هوا الجري على العباءة، وأقصى شدة ليه |

## الحركة والتحكم
| الملف | بيعمل إيه |
|---|---|
| `feet.gd` | بينزّل كل رجل على السطح اللي تحتها |
| `ui/keys.gd` | الزراير، وبتتحفظ لما اللاعب يغيّرها |
| `ui/net.gd` | قواعد البيع والشراء والضرب من غير سيرفر، للتجربة بس |
| `ui/hud.gd`, `ui/windows.gd` | الشاشة والنوافذ |
| `main.gd` | `WALK`, `RUN`, `SNEAK`, `CRAWL` السرعات، و`TALL` طول الجسم واقف وقاعد ونايم |

الشخصية 3 خامات بس (الجسم، العصا، القطع المتحركة)، يعني 3 أوامر رسم في كل مرور.
