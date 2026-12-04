"""Curated German-Vietnamese learning dictionary with memorable examples and mnemonics."""

from __future__ import annotations

import difflib
import re
import unicodedata
from typing import Dict, List, Optional, Tuple

CURATED_DICTIONARY: List[Dict] = [
    {
        "word": "Krankenhaus",
        "article": "das",
        "plural": "die Krankenhäuser",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈkʁaŋkn̩ˌhaʊ̯s/",
        "level": "A1",
        "meaning_vi": "bệnh viện",
        "meaning_en": "hospital",
        "breakdown": "krank (ốm, bệnh) + -en- + Haus (ngôi nhà) → ngôi nhà dành cho người bệnh.",
        "examples": [
            {
                "de": "Mein Bruder arbeitet als Arzt im Krankenhaus.",
                "vi": "Anh trai tôi làm bác sĩ ở bệnh viện."
            },
            {
                "de": "Das Krankenhaus ist nur fünf Minuten entfernt.",
                "vi": "Bệnh viện chỉ cách đây năm phút thôi."
            },
            {
                "de": "Nach dem Unfall musste er ins Krankenhaus fahren.",
                "vi": "Sau vụ tai nạn, anh ấy phải vào bệnh viện."
            }
        ],
        "mnemonic": "Ghép từ siêu dễ: 'krank' (bệnh) + 'Haus' (nhà) = Nhà của người bệnh = Bệnh viện! Mẹo giống: mọi từ kết thúc bằng 'Haus' đều dùng 'das' (das Haus → das Krankenhaus).",
        "image_query": "hospital building modern",
        "tags": ["sức khỏe", "nơi chốn", "A1"]
    },
    {
        "word": "Schmetterling",
        "article": "der",
        "plural": "die Schmetterlinge",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃmɛtɐlɪŋ/",
        "level": "A2",
        "meaning_vi": "con bướm",
        "meaning_en": "butterfly",
        "breakdown": "Schmetter- (từ 'Schmetten' cổ = kem sữa, vì truyền thuyết xưa tin rằng bướm thích ăn trộm kem sữa) + -ling (hậu tố giống đực).",
        "examples": [
            {
                "de": "Ein bunter Schmetterling sitzt auf der gelben Blume.",
                "vi": "Một chú bướm sặc sỡ đang đậu trên bông hoa vàng."
            },
            {
                "de": "Im Frühling fliegen viele Schmetterlinge durch den Garten.",
                "vi": "Vào mùa xuân, nhiều chú bướm bay khắp khu vườn."
            }
        ],
        "mnemonic": "Nghe âm 'Schmetter-ling' rất mạnh như 'đập tan', nhưng thực chất lại là chú bướm mỏng manh! Mẹo giống: 99% danh từ đuôi '-ling' luôn đi với 'der' (der Schmetterling, der Frühling).",
        "image_query": "colorful butterfly flower",
        "tags": ["thiên nhiên", "động vật", "A2"]
    },
    {
        "word": "Handschuh",
        "article": "der",
        "plural": "die Handschuhe",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈhantʃuː/",
        "level": "A1",
        "meaning_vi": "găng tay",
        "meaning_en": "glove",
        "breakdown": "Hand (bàn tay) + Schuh (chiếc giày) → chiếc giày cho bàn tay!",
        "examples": [
            {
                "de": "Im Winter trage ich immer warme Handschuhe.",
                "vi": "Vào mùa đông tôi luôn đeo găng tay ấm."
            },
            {
                "de": "Hast du meinen linken Handschuh gesehen?",
                "vi": "Bạn có thấy chiếc găng tay bên trái của tôi không?"
            }
        ],
        "mnemonic": "Tư duy logic kiểu Đức: 'Hand' (tay) + 'Schuh' (giày) = Giày cho bàn tay = Găng tay! Giống lấy theo từ cuối: 'der Schuh' → 'der Handschuh'.",
        "image_query": "winter knit gloves",
        "tags": ["quần áo", "mùa đông", "A1"]
    },
    {
        "word": "Gemütlichkeit",
        "article": "die",
        "plural": "— (không đếm được)",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈmyːtlɪçkaɪ̯t/",
        "level": "B1",
        "meaning_vi": "sự ấm cúng, thư thái, dễ chịu",
        "meaning_en": "coziness, warmth, pleasant atmosphere",
        "breakdown": "Gemüt (tâm trạng, cõi lòng) + -lich (tính từ) + -keit (hậu tố danh từ hóa giống cái).",
        "examples": [
            {
                "de": "Bei Kerzenschein und Tee spürt man echte Gemütlichkeit.",
                "vi": "Bên ánh nến và tách trà, ta cảm nhận được sự ấm cúng đích thực."
            },
            {
                "de": "Dieses kleine Café strahlt viel Gemütlichkeit aus.",
                "vi": "Quán cà phê nhỏ này toát lên cảm giác rất thư thái dễ chịu."
            }
        ],
        "mnemonic": "Từ văn hóa nổi tiếng của Đức (gần giống 'hygge' của Đan Mạch). Mẹo giống cực dễ: mọi danh từ kết thúc bằng '-keit' hoặc '-heit' 100% là 'die'!",
        "image_query": "cozy candle coffee warm",
        "tags": ["văn hóa", "cảm xúc", "B1"]
    },
    {
        "word": "Fernweh",
        "article": "das",
        "plural": "— (không đếm được)",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfɛʁnˌveː/",
        "level": "B1",
        "meaning_vi": "nỗi nhớ phương xa, khao khát đi du lịch",
        "meaning_en": "wanderlust, longing for distant places",
        "breakdown": "fern (xa xôi) + Weh (nỗi đau, nỗi nhớ) — đối lập với Heimweh (nỗi nhớ nhà).",
        "examples": [
            {
                "de": "Immer wenn ich Reisebilder sehe, bekomme ich Fernweh.",
                "vi": "Mỗi lần xem ảnh du lịch là tôi lại thấy cuồng chân muốn đi xa."
            },
            {
                "de": "Gegen Fernweh hilft nur eine neue Reise!",
                "vi": "Chống lại cơn thèm đi xa chỉ có cách xách ba lô lên đi thôi!"
            }
        ],
        "mnemonic": "So sánh cặp đôi: 'Heim' (nhà) + 'Weh' (đau/nhớ) = nhớ nhà; 'Fern' (xa) + 'Weh' = đau đáu vì nơi xa = thèm du lịch! Đuôi '-weh' luôn đi với 'das'.",
        "image_query": "wanderlust travel train mountains",
        "tags": ["du lịch", "cảm xúc", "B1"]
    },
    {
        "word": "anfangen",
        "article": "",
        "plural": "fängt an · fing an · hat angefangen",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈanˌfaŋən/",
        "level": "A1",
        "meaning_vi": "bắt đầu, khởi đầu",
        "meaning_en": "to begin, to start",
        "breakdown": "an- (tiền tố tách: vào, hướng tới) + fangen (bắt, nắm lấy) → nắm lấy việc gì để bắt đầu.",
        "examples": [
            {
                "de": "Der Deutschkurs fängt um neun Uhr an.",
                "vi": "Lớp tiếng Đức bắt đầu lúc chín giờ."
            },
            {
                "de": "Wann fangen wir mit dem Projekt an?",
                "vi": "Khi nào chúng ta bắt đầu dự án vậy?"
            },
            {
                "de": "Ich habe heute angefangen, jeden Tag zehn Wörter zu lernen.",
                "vi": "Hôm nay tôi đã bắt đầu học mỗi ngày mười từ."
            }
        ],
        "mnemonic": "'an' là động từ tách, khi chia ở thì hiện tại sẽ bị 'đá' ra tận cuối câu: 'Ich fange ... an'. Mẹo nhớ: muốn BẮT ĐẦU (anfangen), phải BẮT (fangen) lấy cơ hội!",
        "image_query": "starting line running beginning",
        "tags": ["động từ tách", "hằng ngày", "A1"]
    },
    {
        "word": "Frühstück",
        "article": "das",
        "plural": "die Frühstücke",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfʁyːˌʃtʏk/",
        "level": "A1",
        "meaning_vi": "bữa sáng",
        "meaning_en": "breakfast",
        "breakdown": "früh (sớm) + Stück (mẩu, miếng) → miếng ăn vào buổi sáng sớm.",
        "examples": [
            {
                "de": "Zum Frühstück trinke ich gern Kaffee und esse ein Brötchen.",
                "vi": "Bữa sáng tôi thích uống cà phê và ăn một chiếc bánh mì nhỏ."
            },
            {
                "de": "Das Frühstück im Hotel ist schon fertig.",
                "vi": "Bữa sáng ở khách sạn đã sẵn sàng rồi."
            }
        ],
        "mnemonic": "'Früh' (sớm) + 'Stück' (miếng bánh) = miếng ăn sáng sớm = Bữa sáng! Giống đi theo 'das Stück' → 'das Frühstück'.",
        "image_query": "breakfast coffee croissant",
        "tags": ["ẩm thực", "hằng ngày", "A1"]
    },
    {
        "word": "Flughafen",
        "article": "der",
        "plural": "die Flughäfen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfluːkˌhaːfn̩/",
        "level": "A1",
        "meaning_vi": "sân bay",
        "meaning_en": "airport",
        "breakdown": "Flug (chuyến bay) + Hafen (bến cảng) → bến cảng của những chuyến bay.",
        "examples": [
            {
                "de": "Wir müssen zwei Stunden vor dem Abflug am Flughafen sein.",
                "vi": "Chúng ta phải có mặt ở sân bay hai tiếng trước giờ bay."
            },
            {
                "de": "Der Bus fährt direkt zum Flughafen.",
                "vi": "Xe buýt chạy thẳng tới sân bay."
            }
        ],
        "mnemonic": "Tàu thủy cập 'Hafen' (cảng biển), còn máy bay cập 'Flug-hafen' (cảng bay = sân bay)! Theo từ cuối 'der Hafen' → 'der Flughafen'.",
        "image_query": "airport airplane terminal",
        "tags": ["du lịch", "giao thông", "A1"]
    },
    {
        "word": "Bahnhof",
        "article": "der",
        "plural": "die Bahnhöfe",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈbaːnˌhoːf/",
        "level": "A1",
        "meaning_vi": "nhà ga tàu hỏa",
        "meaning_en": "train station",
        "breakdown": "Bahn (đường ray, tàu hỏa) + Hof (sân, bến) → sân tập kết của tàu hỏa.",
        "examples": [
            {
                "de": "Treffen wir uns um acht Uhr am Hauptbahnhof?",
                "vi": "Chúng ta gặp nhau lúc 8 giờ ở ga trung tâm nhé?"
            },
            {
                "de": "Der Bahnhof liegt direkt im Zentrum der Stadt.",
                "vi": "Nhà ga nằm ngay tại trung tâm thành phố."
            }
        ],
        "mnemonic": "'Bahn' = tàu/đường ray (như Deutsche Bahn), 'Hof' = sân. 'der Hof' → 'der Bahnhof'. Gặp từ có 'Haupt-' ở trước là 'ga trung tâm' (Hauptbahnhof).",
        "image_query": "train station platform europe",
        "tags": ["du lịch", "giao thông", "A1"]
    },
    {
        "word": "Wochenende",
        "article": "das",
        "plural": "die Wochenenden",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈvɔxn̩ˌʔɛndə/",
        "level": "A1",
        "meaning_vi": "cuối tuần",
        "meaning_en": "weekend",
        "breakdown": "Woche (tuần) + -n- + Ende (kết thúc) → phần kết thúc của tuần.",
        "examples": [
            {
                "de": "Am Wochenende schlafe ich immer bis neun Uhr aus.",
                "vi": "Vào cuối tuần tôi luôn ngủ nướng tới 9 giờ."
            },
            {
                "de": "Schönes Wochenende! Bis Montag!",
                "vi": "Cuối tuần vui vẻ nhé! Hẹn gặp lại thứ Hai!"
            }
        ],
        "mnemonic": "Giống hệt tiếng Anh: 'Woche' (week) + 'Ende' (end) = Cuối tuần! Mẹo giống: 'das Ende' → 'das Wochenende'.",
        "image_query": "weekend relaxing park coffee",
        "tags": ["thời gian", "hằng ngày", "A1"]
    },
    {
        "word": "Kühlschrank",
        "article": "der",
        "plural": "die Kühlschränke",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈkyːlˌʃʁaŋk/",
        "level": "A1",
        "meaning_vi": "tủ lạnh",
        "meaning_en": "refrigerator",
        "breakdown": "kühl (mát, lạnh) + Schrank (cái tủ) → cái tủ làm mát.",
        "examples": [
            {
                "de": "Die Milch steht ganz oben im Kühlschrank.",
                "vi": "Hộp sữa nằm ở ngăn trên cùng trong tủ lạnh."
            },
            {
                "de": "Unser Kühlschrank ist heute völlig leer.",
                "vi": "Hôm nay tủ lạnh nhà mình trống trơn rồi."
            }
        ],
        "mnemonic": "'kühl' nghe gần như 'cool' (mát lạnh), còn 'Schrank' là tủ quần áo/tủ đồ. Tủ mà mát lạnh thì chỉ có thể là TỦ LẠNH! 'der Schrank' → 'der Kühlschrank'.",
        "image_query": "refrigerator kitchen food",
        "tags": ["nhà cửa", "ẩm thực", "A1"]
    },
    {
        "word": "Regenschirm",
        "article": "der",
        "plural": "die Regenschirme",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʁeːɡn̩ˌʃɪʁm/",
        "level": "A1",
        "meaning_vi": "cái ô, cây dù",
        "meaning_en": "umbrella",
        "breakdown": "Regen (mưa) + Schirm (tấm che, màn chắn) → vật che mưa.",
        "examples": [
            {
                "de": "Nimm einen Regenschirm mit, es sieht nach Regen aus.",
                "vi": "Mang theo ô đi nhé, trời trông sắp mưa rồi."
            },
            {
                "de": "Ich habe meinen Regenschirm leider in der U-Bahn vergessen.",
                "vi": "Tiếc quá, tôi để quên cây dù trên tàu điện ngầm rồi."
            }
        ],
        "mnemonic": "'Regen' giống 'rain' (mưa), 'Schirm' là tấm chắn (như Bildschirm = màn hình). Tấm chắn mưa = Cây dù! 'der Schirm' → 'der Regenschirm'.",
        "image_query": "umbrella rain street",
        "tags": ["thời tiết", "đồ vật", "A1"]
    },
    {
        "word": "Sehenswürdigkeit",
        "article": "die",
        "plural": "die Sehenswürdigkeiten",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈzeːənsˌvʏʁdɪçkaɪ̯t/",
        "level": "A2",
        "meaning_vi": "địa điểm tham quan, danh lam thắng cảnh",
        "meaning_en": "sight, tourist attraction",
        "breakdown": "Sehen (nhìn ngắm) + würdig (xứng đáng) + -keit (danh từ hóa) → thứ xứng đáng để ngắm nhìn.",
        "examples": [
            {
                "de": "Das Brandenburger Tor ist eine berühmte Sehenswürdigkeit in Berlin.",
                "vi": "Cổng Brandenburg là một địa điểm tham quan nổi tiếng ở Berlin."
            },
            {
                "de": "Welche Sehenswürdigkeiten sollen wir zuerst besuchen?",
                "vi": "Chúng ta nên đi thăm danh thắng nào trước đây?"
            }
        ],
        "mnemonic": "Từ dài nhưng cắt đôi là hiểu ngay: 'Sehens' (ngắm) + 'würdig' (xứng đáng) + '-keit'. Thấy đuôi '-keit' lập tức chọn 'die'!",
        "image_query": "brandenburg gate berlin landmark",
        "tags": ["du lịch", "văn hóa", "A2"]
    },
    {
        "word": "Geburtstag",
        "article": "der",
        "plural": "die Geburtstage",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈbuːɐ̯tstaːk/",
        "level": "A1",
        "meaning_vi": "ngày sinh nhật",
        "meaning_en": "birthday",
        "breakdown": "Geburt (sự sinh ra) + -s- + Tag (ngày) → ngày sinh ra đời.",
        "examples": [
            {
                "de": "Alles Gute zum Geburtstag!",
                "vi": "Chúc mừng sinh nhật!"
            },
            {
                "de": "Am Samstag feiere ich meinen Geburtstag mit Freunden.",
                "vi": "Thứ Bảy này tôi sẽ tổ chức sinh nhật cùng bạn bè."
            }
        ],
        "mnemonic": "Mọi ngày trong tuần và từ kết thúc bằng 'Tag' (ngày) đều dùng 'der': der Tag → der Geburtstag, der Montag!",
        "image_query": "birthday cake candles celebration",
        "tags": ["lễ hội", "hằng ngày", "A1"]
    },
    {
        "word": "Freundschaft",
        "article": "die",
        "plural": "die Freundschaften",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfʁɔɪ̯ntʃaft/",
        "level": "A2",
        "meaning_vi": "tình bạn",
        "meaning_en": "friendship",
        "breakdown": "Freund (người bạn) + -schaft (hậu tố chỉ mối quan hệ/trạng thái, giống -ship trong friendship).",
        "examples": [
            {
                "de": "Eine gute Freundschaft hält ein ganzes Leben lang.",
                "vi": "Một tình bạn đẹp sẽ bền vững suốt cả cuộc đời."
            },
            {
                "de": "Ich danke dir für deine Treue und Freundschaft.",
                "vi": "Cảm ơn bạn vì sự chân thành và tình bạn này."
            }
        ],
        "mnemonic": "'Freund' = friend, '-schaft' = -ship → Freundschaft = friendship! Quy tắc vàng: 100% danh từ đuôi '-schaft' là 'die'!",
        "image_query": "friends smiling coffee together",
        "tags": ["con người", "cảm xúc", "A2"]
    },
    {
        "word": "Bäckerei",
        "article": "die",
        "plural": "die Bäckereien",
        "part_of_speech": "Danh từ",
        "ipa": "/bɛkəˈʁaɪ̯/",
        "level": "A1",
        "meaning_vi": "tiệm bánh mì",
        "meaning_en": "bakery",
        "breakdown": "Bäcker (thợ làm bánh) + -ei (hậu tố chỉ cửa hàng/nơi làm nghề).",
        "examples": [
            {
                "de": "Morgens duftet es in der Bäckerei herrlich nach frischem Brot.",
                "vi": "Buổi sáng trong tiệm bánh thơm nức mùi bánh mì mới nướng."
            },
            {
                "de": "Ich hole kurz Brezeln aus der Bäckerei.",
                "vi": "Tôi chạy ra tiệm bánh mua mấy chiếc bánh quy vòng đây."
            }
        ],
        "mnemonic": "'Bäcker' (baker) + '-ei' (tiệm). Mọi tiệm/nơi có đuôi '-ei' (Bäckerei, Metzgerei, Polizei) đều dùng 'die'!",
        "image_query": "german bakery fresh bread",
        "tags": ["ẩm thực", "nơi chốn", "A1"]
    },
    {
        "word": "Wörterbuch",
        "article": "das",
        "plural": "die Wörterbücher",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈvœʁtɐˌbuːx/",
        "level": "A1",
        "meaning_vi": "quyển từ điển",
        "meaning_en": "dictionary",
        "breakdown": "Wörter (các từ ngữ, số nhiều của Wort) + Buch (quyển sách) → quyển sách chứa các từ ngữ.",
        "examples": [
            {
                "de": "Schlag das neue Wort im Wörterbuch nach!",
                "vi": "Hãy tra từ mới đó trong từ điển đi!"
            },
            {
                "de": "Ein gutes Wörterbuch hilft mir beim Deutschlernen.",
                "vi": "Một cuốn từ điển tốt giúp ích rất nhiều cho việc học tiếng Đức của tôi."
            }
        ],
        "mnemonic": "'Wörter' (từ vựng) + 'Buch' (sách). Mọi loại sách ghép với '-buch' đều đi với 'das' (das Buch → das Wörterbuch, das Lehrbuch).",
        "image_query": "open dictionary book pages",
        "tags": ["học tập", "đồ vật", "A1"]
    },
    {
        "word": "Fahrrad",
        "article": "das",
        "plural": "die Fahrräder",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfaːɐ̯ˌʁaːt/",
        "level": "A1",
        "meaning_vi": "xe đạp",
        "meaning_en": "bicycle",
        "breakdown": "fahren (đi/lái) + Rad (bánh xe) → phương tiện có bánh xe để đạp đi.",
        "examples": [
            {
                "de": "Bei schönem Wetter fahre ich mit dem Fahrrad zur Arbeit.",
                "vi": "Trời đẹp thì tôi đạp xe đi làm."
            },
            {
                "de": "Mein Fahrrad hat leider einen Platten.",
                "vi": "Tiếc quá, xe đạp của tôi bị xẹp lốp rồi."
            }
        ],
        "mnemonic": "'fahren' (chạy/lái) + 'Rad' (bánh xe). Mẹo nhớ: 'das Rad' (cái bánh xe) → 'das Fahrrad'. Người Đức cũng hay gọi tắt là 'das Rad'.",
        "image_query": "bicycle city street park",
        "tags": ["giao thông", "thể thao", "A1"]
    },
    {
        "word": "U-Bahn",
        "article": "die",
        "plural": "die U-Bahnen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈuːˌbaːn/",
        "level": "A1",
        "meaning_vi": "tàu điện ngầm",
        "meaning_en": "subway, underground train",
        "breakdown": "Viết tắt của 'Untergrundbahn': Untergrund (lòng đất) + Bahn (tàu/đường sắt).",
        "examples": [
            {
                "de": "Mit der U-Bahn bin ich in zehn Minuten im Zentrum.",
                "vi": "Đi tàu điện ngầm thì chỉ 10 phút là tôi vào tới trung tâm."
            },
            {
                "de": "Die nächste U-Bahn kommt in drei Minuten.",
                "vi": "Chuyến tàu điện ngầm tiếp theo sẽ đến trong 3 phút nữa."
            }
        ],
        "mnemonic": "Chữ U viết tắt của 'Untergrund' (dưới lòng đất). Tương tự, S-Bahn là 'Stadtschnellbahn' (tàu nhanh thành phố). Tất cả '-bahn' đều là 'die'!",
        "image_query": "subway metro train station",
        "tags": ["giao thông", "thành phố", "A1"]
    },
    {
        "word": "Zeitung",
        "article": "die",
        "plural": "die Zeitungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈtsaɪ̯tʊŋ/",
        "level": "A1",
        "meaning_vi": "tờ báo",
        "meaning_en": "newspaper",
        "breakdown": "Zeit (thời gian/thời sự) + -ung (hậu tố danh từ hóa giống cái).",
        "examples": [
            {
                "de": "Mein Vater liest jeden Morgen die Zeitung beim Kaffee.",
                "vi": "Bố tôi đọc báo mỗi sáng bên tách cà phê."
            },
            {
                "de": "In der Zeitung steht heute ein spannender Artikel.",
                "vi": "Hôm nay trên báo có một bài viết rất hấp dẫn."
            }
        ],
        "mnemonic": "'Zeit' (thời gian/tin tức thời đại) + đuôi '-ung'. Nhớ nằm lòng: 100% danh từ đuôi '-ung' luôn mang giống cái 'die'!",
        "image_query": "newspaper morning coffee",
        "tags": ["tin tức", "hằng ngày", "A1"]
    },
    {
        "word": "Entschuldigung",
        "article": "die",
        "plural": "die Entschuldigungen",
        "part_of_speech": "Danh từ / Thán từ",
        "ipa": "/ɛntˈʃʊldɪɡʊŋ/",
        "level": "A1",
        "meaning_vi": "xin lỗi / lời xin lỗi",
        "meaning_en": "excuse me / apology",
        "breakdown": "ent- (loại bỏ) + Schuld (lỗi lầm) + -ig + -ung → gỡ bỏ lỗi lầm.",
        "examples": [
            {
                "de": "Entschuldigung, wie komme ich zum Bahnhof?",
                "vi": "Xin lỗi, cho tôi hỏi đường ra nhà ga đi thế nào ạ?"
            },
            {
                "de": "Ich nehme deine Entschuldigung gern an.",
                "vi": "Tôi vui vẻ chấp nhận lời xin lỗi của bạn."
            }
        ],
        "mnemonic": "Nhìn từ dài vậy thôi nhưng tách ra rất rõ: 'ent' (gỡ bỏ) + 'Schuld' (tội lỗi) + '-ung'. Thấy '-ung' là 'die'! Đọc nhấn nhẹ vào âm 'Schul': En-SHUL-di-gung.",
        "image_query": "friendly conversation street help",
        "tags": ["giao tiếp", "lịch sự", "A1"]
    },
    {
        "word": "Erinnerung",
        "article": "die",
        "plural": "die Erinnerungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ɛɐ̯ˈʔɪnəʁʊŋ/",
        "level": "A2",
        "meaning_vi": "ký ức, kỷ niệm, lời nhắc",
        "meaning_en": "memory, reminder",
        "breakdown": "er- + inner (bên trong) + -ung → điều lưu giữ lại ở bên trong tâm trí.",
        "examples": [
            {
                "de": "Dieser Urlaub bleibt eine wunderschöne Erinnerung.",
                "vi": "Kỳ nghỉ này sẽ mãi là một kỷ niệm tuyệt đẹp."
            },
            {
                "de": "Ich habe mir eine Erinnerung im Handy eingestellt.",
                "vi": "Tôi đã đặt một lời nhắc trên điện thoại."
            }
        ],
        "mnemonic": "Thấy chữ 'inner' (bên trong) nằm giữa từ không? Ký ức là thứ nằm sâu BÊN TRONG lòng mình! Và đuôi '-ung' → chắc chắn là 'die'.",
        "image_query": "photo album memories polaroid",
        "tags": ["cảm xúc", "thời gian", "A2"]
    },
    {
        "word": "Hoffnung",
        "article": "die",
        "plural": "die Hoffnungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈhɔfnʊŋ/",
        "level": "A2",
        "meaning_vi": "niềm hy vọng",
        "meaning_en": "hope",
        "breakdown": "hoffen (hy vọng) + -ung (danh từ hóa).",
        "examples": [
            {
                "de": "Gib die Hoffnung niemals auf!",
                "vi": "Đừng bao giờ từ bỏ hy vọng nhé!"
            },
            {
                "de": "Es gibt noch Hoffnung auf gutes Wetter am Wochenende.",
                "vi": "Vẫn còn hy vọng cuối tuần trời sẽ đẹp."
            }
        ],
        "mnemonic": "'hoffen' giống tiếng Anh 'hope' (hy vọng) + đuôi '-ung' → 'die Hoffnung'!",
        "image_query": "sunrise light hope sky",
        "tags": ["cảm xúc", "A2"]
    },
    {
        "word": "Wohnung",
        "article": "die",
        "plural": "die Wohnungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈvoːnʊŋ/",
        "level": "A1",
        "meaning_vi": "căn hộ",
        "meaning_en": "apartment, flat",
        "breakdown": "wohnen (sống, cư trú) + -ung → nơi để sinh sống.",
        "examples": [
            {
                "de": "Wir suchen eine helle Wohnung mit Balkon.",
                "vi": "Chúng tôi đang tìm một căn hộ sáng sủa có ban công."
            },
            {
                "de": "Meine neue Wohnung hat zwei Zimmer und eine kleine Küche.",
                "vi": "Căn hộ mới của tôi có hai phòng và một bếp nhỏ."
            }
        ],
        "mnemonic": "Động từ 'wohnen' (sinh sống) + '-ung' → 'die Wohnung' (căn hộ). Nhớ: 'Haus' là nhà riêng (das Haus), còn 'Wohnung' là căn hộ chung cư (die Wohnung).",
        "image_query": "bright cozy apartment living room",
        "tags": ["nhà cửa", "A1"]
    },
    {
        "word": "Aufgabe",
        "article": "die",
        "plural": "die Aufgaben",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈaʊ̯fˌɡaːbə/",
        "level": "A1",
        "meaning_vi": "nhiệm vụ, bài tập",
        "meaning_en": "task, assignment, exercise",
        "breakdown": "auf- (lên, mở ra) + Gabe (sự trao cho, từ geben) → phần việc được giao cho.",
        "examples": [
            {
                "de": "Diese Aufgabe ist viel leichter, als sie aussieht.",
                "vi": "Bài tập này dễ hơn nhiều so với vẻ ngoài của nó."
            },
            {
                "de": "Meine wichtigste Aufgabe heute ist die Präsentation.",
                "vi": "Nhiệm vụ quan trọng nhất hôm nay của tôi là bài thuyết trình."
            }
        ],
        "mnemonic": "Học sinh đi học hay nghe 'Hausaufgabe' = bài tập về nhà (Haus + Aufgabe). Đuôi '-e' thường đi với 'die' (90% danh từ kết thúc bằng -e là giống cái!).",
        "image_query": "notebook desk study task",
        "tags": ["học tập", "công việc", "A1"]
    },
    {
        "word": "Möglichkeit",
        "article": "die",
        "plural": "die Möglichkeiten",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈmøːklɪçkaɪ̯t/",
        "level": "A2",
        "meaning_vi": "khả năng, cơ hội, phương án",
        "meaning_en": "possibility, opportunity, option",
        "breakdown": "möglich (có thể) + -keit (danh từ hóa).",
        "examples": [
            {
                "de": "Wir haben zwei Möglichkeiten: Zug oder Bus.",
                "vi": "Chúng ta có hai phương án: đi tàu hỏa hoặc xe buýt."
            },
            {
                "de": "Nutze jede Möglichkeit, Deutsch zu sprechen!",
                "vi": "Hãy tận dụng mọi cơ hội để nói tiếng Đức!"
            }
        ],
        "mnemonic": "Nhớ cặp 'möglich' (có thể) → 'Möglichkeit' (khả năng/cơ hội). Đuôi '-keit' luôn đi với 'die'.",
        "image_query": "open doors choice opportunity",
        "tags": ["tư duy", "A2"]
    },
    {
        "word": "Gesundheit",
        "article": "die",
        "plural": "— (không đếm được)",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈzʊnthaɪ̯t/",
        "level": "A1",
        "meaning_vi": "sức khỏe (cũng dùng nói khi ai đó hắt hơi!)",
        "meaning_en": "health (also: bless you!)",
        "breakdown": "gesund (khỏe mạnh) + -heit (hậu tố danh từ hóa giống cái).",
        "examples": [
            {
                "de": "Gesundheit ist wichtiger als Geld.",
                "vi": "Sức khỏe quan trọng hơn tiền bạc."
            },
            {
                "de": "Wenn jemand niest, sagt man in Deutschland: Gesundheit!",
                "vi": "Khi ai đó hắt hơi, ở Đức người ta nói: Chúc khỏe mạnh (Gesundheit)!"
            }
        ],
        "mnemonic": "Chắc bạn từng nghe người nước ngoài nói 'Gesundheit!' khi ai đó hắt hơi — nghĩa đen là 'Chúc sức khỏe!' Đuôi '-heit' = 100% 'die'.",
        "image_query": "healthy fresh fruit sport",
        "tags": ["sức khỏe", "văn hóa", "A1"]
    },
    {
        "word": "Wissenschaft",
        "article": "die",
        "plural": "die Wissenschaften",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈvɪsn̩ʃaft/",
        "level": "B1",
        "meaning_vi": "khoa học",
        "meaning_en": "science",
        "breakdown": "wissen (biết, kiến thức) + -schaft (lĩnh vực/hệ thống) → hệ thống tri thức = khoa học.",
        "examples": [
            {
                "de": "Die Wissenschaft sucht Antworten auf große Fragen.",
                "vi": "Khoa học đi tìm câu trả lời cho những câu hỏi lớn."
            },
            {
                "de": "Sie interessiert sich sehr für Naturwissenschaften.",
                "vi": "Cô ấy rất hứng thú với các môn khoa học tự nhiên."
            }
        ],
        "mnemonic": "'wissen' (biết) + '-schaft' = lĩnh vực của sự hiểu biết = Khoa học! Đuôi '-schaft' luôn là 'die'.",
        "image_query": "science laboratory microscope",
        "tags": ["học tập", "khoa học", "B1"]
    },
    {
        "word": "Mädchen",
        "article": "das",
        "plural": "die Mädchen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈmɛːtçən/",
        "level": "A1",
        "meaning_vi": "cô gái, bé gái",
        "meaning_en": "girl",
        "breakdown": "Magd (thiếu nữ, từ cổ) + -chen (hậu tố thu nhỏ, dễ thương).",
        "examples": [
            {
                "de": "Das kleine Mädchen spielt fröhlich im Park.",
                "vi": "Cô bé nhỏ đang chơi đùa vui vẻ trong công viên."
            },
            {
                "de": "Die Mädchen in meiner Klasse lernen sehr fleißig.",
                "vi": "Các bạn nữ trong lớp tôi học rất chăm chỉ."
            }
        ],
        "mnemonic": "Cú lừa kinh điển của tiếng Đức: 'cô gái' nhưng KHÔNG dùng 'die' mà dùng 'das'! Lý do: MỌI danh từ có đuôi '-chen' hoặc '-lein' (thu nhỏ) 100% là giống trung 'das'!",
        "image_query": "happy girl smiling park",
        "tags": ["con người", "ngữ pháp", "A1"]
    },
    {
        "word": "Brötchen",
        "article": "das",
        "plural": "die Brötchen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈbʁøːtçən/",
        "level": "A1",
        "meaning_vi": "bánh mì nhỏ (ổ tròn kiểu Đức)",
        "meaning_en": "bread roll",
        "breakdown": "Brot (bánh mì) + biến âm ä/ö/ü + -chen (nhỏ bé) → chiếc bánh mì nhỏ.",
        "examples": [
            {
                "de": "Ich kaufe zwei frische Brötchen mit Käse.",
                "vi": "Tôi mua hai chiếc bánh mì nhỏ tươi ăn kèm phô mai."
            },
            {
                "de": "Am Sonntag holen wir immer warme Brötchen.",
                "vi": "Chủ nhật nào nhà tôi cũng đi mua bánh mì nóng."
            }
        ],
        "mnemonic": "'das Brot' (bánh mì lớn) thu nhỏ lại thành 'das Brötchen' (bánh mì nhỏ). Cứ thấy '-chen' là thành giống trung 'das' ngay!",
        "image_query": "crusty bread rolls breakfast",
        "tags": ["ẩm thực", "A1"]
    },
    {
        "word": "Wetter",
        "article": "das",
        "plural": "—",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈvɛtɐ/",
        "level": "A1",
        "meaning_vi": "thời tiết",
        "meaning_en": "weather",
        "breakdown": "Từ gốc Germanic cổ, cùng họ với 'weather' trong tiếng Anh.",
        "examples": [
            {
                "de": "Heute ist das Wetter wunderbar sonnig.",
                "vi": "Hôm nay thời tiết nắng đẹp tuyệt vời."
            },
            {
                "de": "Bei schlechtem Wetter bleiben wir lieber zu Hause.",
                "vi": "Khi thời tiết xấu, chúng tôi thích ở nhà hơn."
            }
        ],
        "mnemonic": "Phát âm gần như 'weather' (W đọc như V: Vét-tờ). Dù đuôi '-er', đây là ngoại lệ nổi tiếng: 'das Wetter' (không phải der).",
        "image_query": "blue sky sunny clouds weather",
        "tags": ["thiên nhiên", "thời tiết", "A1"]
    },
    {
        "word": "Abenteuer",
        "article": "das",
        "plural": "die Abenteuer",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈaːbn̩tɔɪ̯ɐ/",
        "level": "A2",
        "meaning_vi": "cuộc phiêu lưu",
        "meaning_en": "adventure",
        "breakdown": "Từ gốc Latin 'adventura' (điều sắp xảy đến), đọc gần giống 'adventure'.",
        "examples": [
            {
                "de": "Eine Reise allein nach Deutschland ist ein großes Abenteuer.",
                "vi": "Một chuyến đi một mình tới Đức là một cuộc phiêu lưu lớn."
            },
            {
                "de": "Wir sind bereit für das nächste Abenteuer!",
                "vi": "Chúng tôi đã sẵn sàng cho cuộc phiêu lưu tiếp theo!"
            }
        ],
        "mnemonic": "Nhìn thoáng qua giống 'adventure', đọc tách ra thành A-ben-toi-ơ. Trong tiếng Đức đọc 'eu' luôn là 'oi'! Giống: 'das Abenteuer'.",
        "image_query": "mountain hiking adventure backpack",
        "tags": ["du lịch", "A2"]
    },
    {
        "word": "Gedächtnis",
        "article": "das",
        "plural": "die Gedächtnisse",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈdɛçtnɪs/",
        "level": "B1",
        "meaning_vi": "trí nhớ",
        "meaning_en": "memory (capacity to remember)",
        "breakdown": "Ge- + dacht (quá khứ của denken = nghĩ) + -nis → khả năng lưu giữ suy nghĩ.",
        "examples": [
            {
                "de": "Sie hat ein erstaunlich gutes Gedächtnis für Namen.",
                "vi": "Cô ấy có trí nhớ cực kỳ tốt đối với tên người."
            },
            {
                "de": "Mit Eselsbrücken trainiert man das Gedächtnis.",
                "vi": "Nhờ mẹo ghi nhớ, người ta rèn luyện được trí nhớ."
            }
        ],
        "mnemonic": "Phân biệt với 'Erinnerung' (kỷ niệm): 'Gedächtnis' là bộ nhớ/trí nhớ (liên quan đến 'denken' = nghĩ). Đuôi '-nis' phần lớn là 'das'!",
        "image_query": "brain lightbulb memory thinking",
        "tags": ["học tập", "tư duy", "B1"]
    },
    {
        "word": "Schlüssel",
        "article": "der",
        "plural": "die Schlüssel",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃlʏsl̩/",
        "level": "A1",
        "meaning_vi": "chìa khóa",
        "meaning_en": "key",
        "breakdown": "Liên hệ với động từ 'schließen' (đóng, khóa lại) → dụng cụ để khóa/mở.",
        "examples": [
            {
                "de": "Wo habe ich bloß meinen Hausschlüssel hingelegt?",
                "vi": "Tôi đã đặt chìa khóa nhà ở đâu rồi nhỉ?"
            },
            {
                "de": "Übung ist der Schlüssel zum Erfolg.",
                "vi": "Luyện tập chính là chìa khóa dẫn đến thành công."
            }
        ],
        "mnemonic": "'schließen' là khóa cửa, 'Schlüssel' là chìa khóa. Mẹo giống: đồ vật có đuôi '-el' thường là 'der' (der Schlüssel, der Löffel = thìa).",
        "image_query": "brass house keys lock",
        "tags": ["đồ vật", "nhà cửa", "A1"]
    },
    {
        "word": "Traum",
        "article": "der",
        "plural": "die Träume",
        "part_of_speech": "Danh từ",
        "ipa": "/tʁaʊ̯m/",
        "level": "A2",
        "meaning_vi": "giấc mơ, ước mơ",
        "meaning_en": "dream",
        "breakdown": "Cùng gốc với 'dream' trong tiếng Anh; số nhiều thêm umlaut thành 'die Träume'.",
        "examples": [
            {
                "de": "Mein größter Traum ist es, fließend Deutsch zu sprechen.",
                "vi": "Ước mơ lớn nhất của tôi là nói tiếng Đức trôi chảy."
            },
            {
                "de": "Letzte Nacht hatte ich einen seltsamen Traum.",
                "vi": "Đêm qua tôi đã có một giấc mơ kỳ lạ."
            }
        ],
        "mnemonic": "Chữ 'au' đọc là 'ao', nên đọc như 'Trao-m' (gần như 'dream'). Đừng nhầm với 'der Baum' (cái cây) nhé: T-raum là mơ, B-aum là cây!",
        "image_query": "starry night sky dream clouds",
        "tags": ["cảm xúc", "A2"]
    },
    {
        "word": "Kaffee",
        "article": "der",
        "plural": "die Kaffees",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈkafe/",
        "level": "A1",
        "meaning_vi": "cà phê",
        "meaning_en": "coffee",
        "breakdown": "Từ quốc tế mượn từ tiếng Ả Rập/Thổ Nhĩ Kỳ, nhấn âm tiết đầu 'KAF-fee' (hoặc 'kaf-FEE' ở Áo).",
        "examples": [
            {
                "de": "Ohne eine Tasse Kaffee werde ich morgens nicht wach.",
                "vi": "Không có một tách cà phê là buổi sáng tôi chẳng tỉnh nổi."
            },
            {
                "de": "Möchtest du deinen Kaffee mit Milch und Zucker?",
                "vi": "Bạn muốn uống cà phê với sữa và đường không?"
            }
        ],
        "mnemonic": "Mẹo giống đồ uống cực dễ: các thức uống có cồn hoặc kích thích như 'der Kaffee', 'der Tee', 'der Wein', 'der Saft' đều dùng 'der' (trừ 'das Bier' và 'das Wasser')!",
        "image_query": "cup of coffee latte art",
        "tags": ["ẩm thực", "hằng ngày", "A1"]
    },
    {
        "word": "Nachbar",
        "article": "der",
        "plural": "die Nachbarn",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈnaxbaːɐ̯/",
        "level": "A1",
        "meaning_vi": "hàng xóm",
        "meaning_en": "neighbor",
        "breakdown": "nah (gần) + Bauer (người ở/làm nông) → người sống ở gần bên.",
        "examples": [
            {
                "de": "Unser neuer Nachbar ist sehr freundlich und hilfsbereit.",
                "vi": "Người hàng xóm mới của chúng tôi rất thân thiện và hay giúp đỡ."
            },
            {
                "de": "Die Nachbarn haben uns zum Grillen eingeladen.",
                "vi": "Hàng xóm đã mời chúng tôi sang ăn tiệc nướng."
            }
        ],
        "mnemonic": "'Nachbar' phát âm gần giống 'neighbor'! Hàng xóm nữ thì thêm '-in': 'die Nachbarin'.",
        "image_query": "neighbors talking friendly house",
        "tags": ["con người", "A1"]
    },
    {
        "word": "Flohmarkt",
        "article": "der",
        "plural": "die Flohmärkte",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfloːˌmaʁkt/",
        "level": "A2",
        "meaning_vi": "chợ trời, chợ đồ cũ",
        "meaning_en": "flea market",
        "breakdown": "Floh (con bọ chét) + Markt (khu chợ) → chợ đồ cũ (dịch sát nghĩa như 'flea market').",
        "examples": [
            {
                "de": "Am Sonntag gehe ich gern über den Flohmarkt.",
                "vi": "Chủ nhật tôi thích đi dạo ở chợ đồ cũ."
            },
            {
                "de": "Auf dem Flohmarkt findet man manchmal echte Schätze.",
                "vi": "Ở chợ trời đôi khi tìm được những món đồ quý thật sự đấy."
            }
        ],
        "mnemonic": "Chợ đồ cũ ở Đức rất nổi tiếng cuối tuần! Nhớ đúng y như tiếng Anh: Floh = flea (bọ chét), Markt = market (chợ). 'der Markt' → 'der Flohmarkt'.",
        "image_query": "vintage flea market antiques",
        "tags": ["mua sắm", "văn hóa", "A2"]
    },
    {
        "word": "aufwachen",
        "article": "",
        "plural": "wacht auf · wachte auf · ist aufgewacht",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈaʊ̯fˌvaxn̩/",
        "level": "A1",
        "meaning_vi": "tỉnh giấc, thức dậy",
        "meaning_en": "to wake up",
        "breakdown": "auf- (lên, mở ra) + wachen (tỉnh táo) → mở mắt tỉnh dậy.",
        "examples": [
            {
                "de": "Ich wache jeden Tag um sieben Uhr auf.",
                "vi": "Tôi tỉnh giấc lúc 7 giờ mỗi ngày."
            },
            {
                "de": "Heute bin ich schon vor dem Wecker aufgewacht.",
                "vi": "Hôm nay tôi đã tỉnh dậy trước cả chuông báo thức."
            }
        ],
        "mnemonic": "'aufwachen' = mở mắt tỉnh giấc (trạng thái thay đổi, nên thì quá khứ đi với 'sein': ist aufgewacht!). Còn 'aufstehen' mới là bước chân ra khỏi giường.",
        "image_query": "morning sunlight waking up bed",
        "tags": ["động từ tách", "hằng ngày", "A1"]
    },
    {
        "word": "einkaufen",
        "article": "",
        "plural": "kauft ein · kaufte ein · hat eingekauft",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈaɪ̯nˌkaʊ̯fn̩/",
        "level": "A1",
        "meaning_vi": "đi mua sắm, mua đồ ăn thức uống",
        "meaning_en": "to go shopping, to buy groceries",
        "breakdown": "ein- (vào trong giỏ) + kaufen (mua) → mua cho vào giỏ.",
        "examples": [
            {
                "de": "Wir müssen heute Abend noch für das Abendessen einkaufen.",
                "vi": "Tối nay chúng ta vẫn phải đi mua đồ cho bữa tối."
            },
            {
                "de": "Samstags kaufe ich auf dem Wochenmarkt ein.",
                "vi": "Thứ Bảy tôi thường đi mua đồ ở chợ phiên."
            }
        ],
        "mnemonic": "'kaufen' là mua một món đồ cụ thể (Ich kaufe ein Buch), còn 'einkaufen' là đi chợ/siêu thị mua sắm nói chung (động từ tách: Ich kaufe im Supermarkt ein).",
        "image_query": "grocery shopping basket vegetables",
        "tags": ["động từ tách", "mua sắm", "A1"]
    },
    {
        "word": "fernsehen",
        "article": "",
        "plural": "sieht fern · sah fern · hat ferngesehen",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈfɛʁnˌzeːən/",
        "level": "A1",
        "meaning_vi": "xem tivi",
        "meaning_en": "to watch TV",
        "breakdown": "fern (từ xa) + sehen (nhìn thấy) → nhìn hình ảnh từ xa = xem tivi.",
        "examples": [
            {
                "de": "Am Abend sieht die ganze Familie zusammen fern.",
                "vi": "Buổi tối cả gia đình cùng xem tivi với nhau."
            },
            {
                "de": "Ich sehe nicht oft fern, lieber lese ich ein Buch.",
                "vi": "Tôi không hay xem tivi, tôi thích đọc sách hơn."
            }
        ],
        "mnemonic": "Chữ 'tele' trong television cũng có nghĩa là 'xa' (fern)! Chú ý 'sehen' là động từ bất quy tắc: ich sehe fern, nhưng er/sie SIEHT fern!",
        "image_query": "watching television cozy sofa",
        "tags": ["động từ tách", "giải trí", "A1"]
    },
    {
        "word": "verstehen",
        "article": "",
        "plural": "versteht · verstand · hat verstanden",
        "part_of_speech": "Động từ (không tách)",
        "ipa": "/fɛɐ̯ˈʃteːən/",
        "level": "A1",
        "meaning_vi": "hiểu, thấu hiểu",
        "meaning_en": "to understand",
        "breakdown": "ver- (tiền tố KHÔNG tách) + stehen (đứng) → đứng vững trước một ý tưởng = hiểu rõ.",
        "examples": [
            {
                "de": "Entschuldigung, ich habe das nicht ganz verstanden.",
                "vi": "Xin lỗi, tôi chưa hiểu rõ lắm phần đó."
            },
            {
                "de": "Wir verstehen uns wirklich sehr gut.",
                "vi": "Chúng tôi rất hiểu ý nhau."
            }
        ],
        "mnemonic": "Mẹo tiền tố vàng: gặp 'ver-' (verstehen, vergessen, versuchen) thì KHÔNG BAO GIỜ tách, và quá khứ phân từ cũng KHÔNG có 'ge-' (verstanden, không phải geverstanden)!",
        "image_query": "lightbulb idea understanding",
        "tags": ["động từ", "học tập", "A1"]
    },
    {
        "word": "vergessen",
        "article": "",
        "plural": "vergisst · vergaß · hat vergessen",
        "part_of_speech": "Động từ (không tách)",
        "ipa": "/fɛɐ̯ˈɡɛsn̩/",
        "level": "A1",
        "meaning_vi": "quên",
        "meaning_en": "to forget",
        "breakdown": "ver- (mất đi, biến mất) + -gessen (nắm giữ) → tuột khỏi tay = quên.",
        "examples": [
            {
                "de": "Vergiss deinen Regenschirm nicht!",
                "vi": "Đừng quên mang ô nhé!"
            },
            {
                "de": "Oh nein, ich habe meine Hausaufgaben vergessen.",
                "vi": "Ôi không, tôi quên mang bài tập về nhà rồi."
            }
        ],
        "mnemonic": "Giống 'forget' trong tiếng Anh (for-get → ver-gessen)! Quá khứ phân từ giữ nguyên 'vergessen' vì có tiền tố 'ver-'.",
        "image_query": "sticky note reminder forget",
        "tags": ["động từ", "hằng ngày", "A1"]
    },
    {
        "word": "ausprobieren",
        "article": "",
        "plural": "probiert aus · probierte aus · hat ausprobiert",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈaʊ̯spʁoˌbiːʁən/",
        "level": "A2",
        "meaning_vi": "thử nghiệm, thử xem sao",
        "meaning_en": "to try out",
        "breakdown": "aus- (ra hết) + probieren (thử) → thử cho ra lẽ.",
        "examples": [
            {
                "de": "Ich möchte dieses neue Rezept heute Abend ausprobieren.",
                "vi": "Tối nay tôi muốn thử nấu công thức mới này xem sao."
            },
            {
                "de": "Probier doch einfach mal diese App aus!",
                "vi": "Bạn cứ thử dùng ứng dụng này xem sao đi!"
            }
        ],
        "mnemonic": "Động từ có đuôi '-ieren' (probieren, studieren, telefonieren) KHÔNG thêm 'ge-' ở quá khứ: 'ausprobiert' (chứ không phải ausgeprobiert!).",
        "image_query": "cooking tasting trying new recipe",
        "tags": ["động từ tách", "A2"]
    },
    {
        "word": "reisen",
        "article": "",
        "plural": "reist · reiste · ist gereist",
        "part_of_speech": "Động từ",
        "ipa": "/ˈʁaɪ̯zn̩/",
        "level": "A1",
        "meaning_vi": "du lịch, đi xa",
        "meaning_en": "to travel",
        "breakdown": "Động từ quy tắc; danh từ tương ứng là 'die Reise' (chuyến đi).",
        "examples": [
            {
                "de": "Wir reisen im Sommer gern mit dem Zug durch Europa.",
                "vi": "Mùa hè chúng tôi thích đi du lịch bằng tàu hỏa khắp châu Âu."
            },
            {
                "de": "Letztes Jahr bin ich zum ersten Mal nach München gereist.",
                "vi": "Năm ngoái lần đầu tiên tôi đã đi du lịch tới Munich."
            }
        ],
        "mnemonic": "Lưu ý cách đọc: 'ei' đọc là 'ai', 's' đứng trước nguyên âm đọc như 'z' → đọc là 'RAI-zần'! Di chuyển từ nơi này sang nơi khác nên đi với 'sein': ist gereist.",
        "image_query": "suitcase travel map train",
        "tags": ["du lịch", "động từ", "A1"]
    },
    {
        "word": "kochen",
        "article": "",
        "plural": "kocht · kochte · hat gekocht",
        "part_of_speech": "Động từ",
        "ipa": "/ˈkɔxn̩/",
        "level": "A1",
        "meaning_vi": "nấu ăn, đun sôi",
        "meaning_en": "to cook, to boil",
        "breakdown": "Động từ quy tắc hoàn toàn; liên quan tới 'der Koch' (đầu bếp) và 'die Küche' (nhà bếp).",
        "examples": [
            {
                "de": "Am Sonntag kochen wir zusammen Pho.",
                "vi": "Chủ nhật chúng tôi cùng nhau nấu phở."
            },
            {
                "de": "Das Wasser kocht schon, wir können Tee machen.",
                "vi": "Nước sôi rồi đấy, mình pha trà được rồi."
            }
        ],
        "mnemonic": "'kochen' gần âm với 'cook' (nhưng chữ 'ch' sau 'o' đọc khò nhẹ ở cuống họng). Cả nhà dễ nhớ: Koch (đầu bếp) → Küche (bếp) → kochen (nấu).",
        "image_query": "cooking pot kitchen soup",
        "tags": ["ẩm thực", "động từ", "A1"]
    },
    {
        "word": "spazieren gehen",
        "article": "",
        "plural": "geht spazieren · ging spazieren · ist spazieren gegangen",
        "part_of_speech": "Cụm động từ",
        "ipa": "/ʃpaˈtsiːʁən ˈɡeːən/",
        "level": "A1",
        "meaning_vi": "đi dạo",
        "meaning_en": "to go for a walk",
        "breakdown": "spazieren (dạo chơi thư giãn) + gehen (đi) → đi dạo.",
        "examples": [
            {
                "de": "Nach dem Essen gehen wir oft im Park spazieren.",
                "vi": "Sau bữa ăn chúng tôi thường đi dạo trong công viên."
            },
            {
                "de": "Möchtest du mit mir spazieren gehen?",
                "vi": "Bạn có muốn đi dạo cùng tôi không?"
            }
        ],
        "mnemonic": "Nhớ quy tắc 'sp-' đầu từ trong tiếng Đức đọc thành 'shp-' → đọc là 'shpa-TSI-rần gê-ần'. Dùng rất nhiều trong giao tiếp hằng ngày!",
        "image_query": "walking path autumn park trees",
        "tags": ["hằng ngày", "giải trí", "A1"]
    },
    {
        "word": "gemütlich",
        "article": "",
        "plural": "gemütlicher · am gemütlichsten",
        "part_of_speech": "Tính từ",
        "ipa": "/ɡəˈmyːtlɪç/",
        "level": "A2",
        "meaning_vi": "ấm cúng, thoải mái, dễ chịu",
        "meaning_en": "cozy, comfortable",
        "breakdown": "Gemüt (tâm hồn) + -lich (tính từ) → làm dễ chịu tâm hồn.",
        "examples": [
            {
                "de": "Das Wohnzimmer ist sehr gemütlich eingerichtet.",
                "vi": "Phòng khách được bài trí rất ấm cúng."
            },
            {
                "de": "Machen wir es uns auf dem Sofa gemütlich!",
                "vi": "Hãy ngồi thật thoải mái trên ghế sofa đi nào!"
            }
        ],
        "mnemonic": "Tính từ gốc của danh từ 'die Gemütlichkeit'. Nhớ âm 'ü' chu môi như khi thổi sáo nhẹ: gơ-MUYT-lịch.",
        "image_query": "cozy living room blanket tea",
        "tags": ["tính từ", "nhà cửa", "A2"]
    },
    {
        "word": "pünktlich",
        "article": "",
        "plural": "pünktlicher · am pünktlichsten",
        "part_of_speech": "Tính từ",
        "ipa": "/ˈpʏŋktlɪç/",
        "level": "A1",
        "meaning_vi": "đúng giờ",
        "meaning_en": "punctual, on time",
        "breakdown": "Punkt (điểm, mốc giờ đúng) + -lich → đúng ngay tại điểm hẹn.",
        "examples": [
            {
                "de": "In Deutschland ist es wichtig, pünktlich zu sein.",
                "vi": "Ở Đức, việc đến đúng giờ rất quan trọng."
            },
            {
                "de": "Der Zug fährt heute ausnahmsweise pünktlich ab.",
                "vi": "Hôm nay tàu khởi hành đúng giờ một cách đáng ngạc nhiên."
            }
        ],
        "mnemonic": "Nghĩ đến 'Punkt' (chính xác một điểm = point) → 'pünktlich' = punctual (đúng giờ). Gắn liền với văn hóa đúng giờ của người Đức!",
        "image_query": "pocket watch clock on time",
        "tags": ["tính từ", "văn hóa", "A1"]
    },
    {
        "word": "fleißig",
        "article": "",
        "plural": "fleißiger · am fleißigsten",
        "part_of_speech": "Tính từ",
        "ipa": "/ˈflaɪ̯sɪç/",
        "level": "A2",
        "meaning_vi": "chăm chỉ, siêng năng",
        "meaning_en": "diligent, hardworking",
        "breakdown": "Fleiß (sự cần cù) + -ig (tính từ).",
        "examples": [
            {
                "de": "Wer fleißig übt, spricht bald sicher Deutsch.",
                "vi": "Ai chăm chỉ luyện tập thì chẳng bao lâu sẽ nói tiếng Đức tự tin."
            },
            {
                "de": "Die Biene ist ein sehr fleißiges Tier.",
                "vi": "Con ong là một loài vật rất chăm chỉ."
            }
        ],
        "mnemonic": "Nhớ âm 'Flai-xịch': đọc gần như 'fly' — chăm chỉ bay đi làm việc như con ong! Chữ 'ß' đọc như 'ss' sắc gọn.",
        "image_query": "honeybee flower working hard",
        "tags": ["tính từ", "học tập", "A2"]
    },
    {
        "word": "neugierig",
        "article": "",
        "plural": "neugieriger · am neugierigsten",
        "part_of_speech": "Tính từ",
        "ipa": "/ˈnɔɪ̯ˌɡiːʁɪç/",
        "level": "A2",
        "meaning_vi": "tò mò, ham học hỏi",
        "meaning_en": "curious",
        "breakdown": "neu (mới) + Gier (sự thèm muốn) + -ig → thèm biết những điều mới mẻ.",
        "examples": [
            {
                "de": "Kinder sind von Natur aus sehr neugierig.",
                "vi": "Trẻ con vốn dĩ rất tò mò."
            },
            {
                "de": "Ich bin neugierig, was im Paket steckt.",
                "vi": "Tôi tò mò muốn biết bên trong bưu kiện có gì quá."
            }
        ],
        "mnemonic": "'neu' = new (mới), 'gierig' = thèm khát. Thèm biết cái MỚI = TÒ MÒ! Cách đọc: 'neu' là 'noi' → NOI-gi-rịch.",
        "image_query": "cat looking curious window",
        "tags": ["tính từ", "tính cách", "A2"]
    },
    {
        "word": "lecker",
        "article": "",
        "plural": "leckerer · am leckersten",
        "part_of_speech": "Tính từ",
        "ipa": "/ˈlɛkɐ/",
        "level": "A1",
        "meaning_vi": "ngon miệng",
        "meaning_en": "delicious, tasty",
        "breakdown": "Liên quan đến 'lecken' (liếm môi) → ngon đến mức muốn liếm môi!",
        "examples": [
            {
                "de": "Die Suppe schmeckt wirklich sehr lecker!",
                "vi": "Món súp này ăn ngon thật sự luôn!"
            },
            {
                "de": "Zum Nachtisch gibt es einen leckeren Apfelkuchen.",
                "vi": "Món tráng miệng hôm nay có bánh táo ngon tuyệt."
            }
        ],
        "mnemonic": "'lecken' là liếm, đồ ăn ngon đến mức liếm mép là 'lecker'! Từ khen đồ ăn phổ biến nhất ở Đức.",
        "image_query": "delicious apple pie dessert",
        "tags": ["tính từ", "ẩm thực", "A1"]
    },
    {
        "word": "zufrieden",
        "article": "",
        "plural": "zufriedener · am zufriedensten",
        "part_of_speech": "Tính từ",
        "ipa": "/tsuˈfʁiːdn̩/",
        "level": "A2",
        "meaning_vi": "hài lòng, mãn nguyện",
        "meaning_en": "satisfied, content",
        "breakdown": "zu (đến, với) + Frieden (hòa bình, bình yên) → tâm trạng bình yên, hài lòng.",
        "examples": [
            {
                "de": "Ich bin mit meinem Ergebnis sehr zufrieden.",
                "vi": "Tôi rất hài lòng với kết quả của mình."
            },
            {
                "de": "Bist du mit dem neuen Job zufrieden?",
                "vi": "Bạn có hài lòng với công việc mới không?"
            }
        ],
        "mnemonic": "Thấy từ 'Frieden' (hòa bình/bình an) ở giữa không? Khi lòng bình yên ('zu Frieden'), ta cảm thấy HÀI LÒNG! Đi với giới từ 'mit': zufrieden mit + Dativ.",
        "image_query": "happy person smiling peaceful",
        "tags": ["tính từ", "cảm xúc", "A2"]
    },
    {
        "word": "trotzdem",
        "article": "",
        "plural": "—",
        "part_of_speech": "Liên từ / Trạng từ",
        "ipa": "/ˈtʁɔtsdeːm/",
        "level": "A2",
        "meaning_vi": "tuy nhiên, mặc dù vậy",
        "meaning_en": "nevertheless, even so",
        "breakdown": "trotz (bất chấp) + dem (điều đó) → bất chấp điều đó, vẫn...",
        "examples": [
            {
                "de": "Es regnet stark. Trotzdem gehen wir spazieren.",
                "vi": "Trời mưa to. Tuy nhiên chúng tôi vẫn đi dạo."
            },
            {
                "de": "Der Text war schwer, ich habe ihn trotzdem verstanden.",
                "vi": "Đoạn văn khó, nhưng dù vậy tôi vẫn hiểu được."
            }
        ],
        "mnemonic": "Cực quan trọng cho ngữ pháp A2: sau 'trotzdem' ở đầu câu, ĐỘNG TỪ đứng ngay vị trí số 2 (Trotzdem + Động từ + Chủ ngữ)!",
        "image_query": "umbrella walking in rain",
        "tags": ["liên từ", "ngữ pháp", "A2"]
    },
    {
        "word": "deshalb",
        "article": "",
        "plural": "—",
        "part_of_speech": "Liên từ / Trạng từ",
        "ipa": "/ˈdɛshalp/",
        "level": "A2",
        "meaning_vi": "vì vậy, do đó",
        "meaning_en": "therefore, that's why",
        "breakdown": "des (của điều đó) + halb (vì cớ) → vì điều đó nên...",
        "examples": [
            {
                "de": "Ich bin müde, deshalb gehe ich früh ins Bett.",
                "vi": "Tôi mệt rồi, vì vậy tôi đi ngủ sớm."
            },
            {
                "de": "Sie liebt Musik, deshalb lernt sie Klavier.",
                "vi": "Cô ấy yêu âm nhạc, do đó cô ấy học đàn piano."
            }
        ],
        "mnemonic": "Phân biệt nhanh: 'weil' = vì (đá động từ ra cuối câu), còn 'deshalb' = vì vậy (động từ đứng ngay sau deshalb!).",
        "image_query": "arrow cause effect direction",
        "tags": ["liên từ", "ngữ pháp", "A2"]
    },
    {
        "word": "Feierabend",
        "article": "der",
        "plural": "die Feierabende",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfaɪ̯ɐˌʔaːbn̩t/",
        "level": "A2",
        "meaning_vi": "giờ tan làm, thời gian nghỉ ngơi buổi tối",
        "meaning_en": "closing time, end of the workday",
        "breakdown": "Feier (ăn mừng, nghỉ lễ) + Abend (buổi tối) → buổi tối thư giãn sau giờ làm.",
        "examples": [
            {
                "de": "Endlich Feierabend! Jetzt trinke ich ein kühles Getränk.",
                "vi": "Cuối cùng cũng tan làm rồi! Giờ mình uống một ly mát lạnh thôi."
            },
            {
                "de": "Schönen Feierabend!",
                "vi": "Chúc buổi tối tan làm vui vẻ nhé!"
            }
        ],
        "mnemonic": "Một từ siêu dễ thương trong văn hóa công sở Đức: tan ca là họ chúc nhau 'Schönen Feierabend!' Giống lấy theo 'der Abend' → 'der Feierabend'.",
        "image_query": "sunset cafe relaxing after work",
        "tags": ["công việc", "văn hóa", "A2"]
    },
    {
        "word": "Erdbeere",
        "article": "die",
        "plural": "die Erdbeeren",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈeːɐ̯tˌbeːʁə/",
        "level": "A1",
        "meaning_vi": "quả dâu tây",
        "meaning_en": "strawberry",
        "breakdown": "Erde (mặt đất) + Beere (quả mọng) → quả mọng mọc sát mặt đất.",
        "examples": [
            {
                "de": "Im Sommer esse ich am liebsten frische Erdbeeren mit Sahne.",
                "vi": "Vào mùa hè tôi thích nhất ăn dâu tây tươi với kem."
            },
            {
                "de": "Die Erdbeeren auf dem Markt sind heute besonders süß.",
                "vi": "Dâu tây ngoài chợ hôm nay ngọt đặc biệt luôn."
            }
        ],
        "mnemonic": "'Erde' = mặt đất (Earth), 'Beere' = berry (quả mọng). Quả mọng mọc trên đất là dâu tây! Mọi loại quả đuôi '-beere' đều là 'die' (die Erdbeere, die Blaubeere).",
        "image_query": "fresh red strawberries basket",
        "tags": ["ẩm thực", "thiên nhiên", "A1"]
    },
    {
        "word": "Schildkröte",
        "article": "die",
        "plural": "die Schildkröten",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃɪltˌkʁøːtə/",
        "level": "A2",
        "meaning_vi": "con rùa",
        "meaning_en": "turtle, tortoise",
        "breakdown": "Schild (cái khiên) + Kröte (con cóc) → con cóc có mang cái khiên trên lưng!",
        "examples": [
            {
                "de": "Die Schildkröte bewegt sich ganz langsam über den Sand.",
                "vi": "Chú rùa bò thật chậm rãi trên bãi cát."
            },
            {
                "de": "Schildkröten können über hundert Jahre alt werden.",
                "vi": "Loài rùa có thể sống tới hơn một trăm tuổi."
            }
        ],
        "mnemonic": "Hình ảnh hài hước khó quên: người Đức gọi con rùa là 'con cóc đeo khiên' (Schild + Kröte)! Đuôi '-e' → 'die Schildkröte'.",
        "image_query": "sea turtle swimming ocean",
        "tags": ["động vật", "A2"]
    },
    {
        "word": "Glühbirne",
        "article": "die",
        "plural": "die Glühbirnen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈɡlyːˌbɪʁnə/",
        "level": "B1",
        "meaning_vi": "bóng đèn sợi đốt / bóng đèn tròn",
        "meaning_en": "light bulb",
        "breakdown": "glühen (phát sáng rực) + Birne (quả lê) → quả lê phát sáng!",
        "examples": [
            {
                "de": "Die Glühbirne im Flur ist kaputt, wir müssen sie wechseln.",
                "vi": "Bóng đèn ở hành lang bị hỏng rồi, mình phải thay thôi."
            },
            {
                "de": "Eine helle Glühbirne erleuchtet das ganze Zimmer.",
                "vi": "Một bóng đèn sáng rọi sáng cả căn phòng."
            }
        ],
        "mnemonic": "Hình dạng bóng đèn tròn giống hệt QUẢ LÊ (die Birne) phát sáng (glühen)! Đuôi '-e' → 'die Glühbirne'.",
        "image_query": "glowing light bulb warm",
        "tags": ["đồ vật", "nhà cửa", "B1"]
    },
    {
        "word": "Sonnenuntergang",
        "article": "der",
        "plural": "die Sonnenuntergänge",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈzɔnənˌʔʊntɐɡaŋ/",
        "level": "A2",
        "meaning_vi": "hoàng hôn, cảnh mặt trời lặn",
        "meaning_en": "sunset",
        "breakdown": "Sonne (mặt trời) + -n- + Untergang (sự đi xuống) → mặt trời đi xuống.",
        "examples": [
            {
                "de": "Am Meer haben wir einen traumhaften Sonnenuntergang gesehen.",
                "vi": "Ở biển chúng tôi đã ngắm một cảnh hoàng hôn đẹp như mơ."
            },
            {
                "de": "Kurz vor Sonnenuntergang wird der Himmel rosa.",
                "vi": "Ngay trước lúc mặt trời lặn, bầu trời chuyển sang màu hồng."
            }
        ],
        "mnemonic": "Ghép ngược là ra bình minh: Sonnen-AUF-gang (đi lên = bình minh) vs. Sonnen-UNTER-gang (đi xuống = hoàng hôn). Cả hai đều là 'der' theo 'der Gang'!",
        "image_query": "sunset ocean orange sky",
        "tags": ["thiên nhiên", "du lịch", "A2"]
    },
    {
        "word": "Staubsauger",
        "article": "der",
        "plural": "die Staubsauger",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃtaʊ̯pˌzaʊ̯ɡɐ/",
        "level": "A2",
        "meaning_vi": "máy hút bụi",
        "meaning_en": "vacuum cleaner",
        "breakdown": "Staub (bụi) + Sauger (máy hút, từ saugen = hút) → máy hút bụi.",
        "examples": [
            {
                "de": "Der neue Staubsauger ist zum Glück sehr leise.",
                "vi": "May quá, chiếc máy hút bụi mới chạy rất êm."
            },
            {
                "de": "Kannst du bitte kurz mit dem Staubsauger durch das Wohnzimmer gehen?",
                "vi": "Bạn hút bụi nhanh phòng khách giúp mình một chút được không?"
            }
        ],
        "mnemonic": "Mẹo siêu chuẩn: danh từ chỉ thiết bị/máy móc hoặc người làm nghề có đuôi '-er' hầu hết là 'der' (der Staubsauger, der Drucker = máy in, der Lehrer = giáo viên).",
        "image_query": "vacuum cleaner living room floor",
        "tags": ["nhà cửa", "đồ vật", "A2"]
    },
    {
        "word": "Bibliothek",
        "article": "die",
        "plural": "die Bibliotheken",
        "part_of_speech": "Danh từ",
        "ipa": "/biblioˈteːk/",
        "level": "A1",
        "meaning_vi": "thư viện",
        "meaning_en": "library",
        "breakdown": "Gốc Hy Lạp: biblio (sách) + theke (nơi cất giữ).",
        "examples": [
            {
                "de": "In der Bibliothek ist es angenehm ruhig zum Lernen.",
                "vi": "Trong thư viện yên tĩnh dễ chịu rất thích hợp để học bài."
            },
            {
                "de": "Ich leihe mir zwei Bücher aus der Bibliothek aus.",
                "vi": "Tôi mượn hai quyển sách từ thư viện."
            }
        ],
        "mnemonic": "Danh từ kết thúc bằng '-thek' (Bibliothek, Diskothek, Videothek) luôn đi với 'die'! Nhấn trọng âm ở cuối: bi-bli-o-TÊK.",
        "image_query": "library bookshelves reading room",
        "tags": ["học tập", "nơi chốn", "A1"]
    },
    {
        "word": "Eichhörnchen",
        "article": "das",
        "plural": "die Eichhörnchen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈaɪ̯çˌhœʁnçən/",
        "level": "B1",
        "meaning_vi": "con sóc",
        "meaning_en": "squirrel",
        "breakdown": "Eiche (cây sồi) + Hörnchen (cái sừng nhỏ) → sinh vật nhỏ trên cây sồi.",
        "examples": [
            {
                "de": "Ein flinkes Eichhörnchen klettert den Baum hinauf.",
                "vi": "Một chú sóc nhanh nhẹn đang trèo lên cây."
            },
            {
                "de": "Viele Leute finden das Wort Eichhörnchen schwer auszusprechen.",
                "vi": "Nhiều người thấy từ Eichhörnchen phát âm hơi khó."
            }
        ],
        "mnemonic": "Từ thử thách phát âm kinh điển của tiếng Đức! Tách làm 3 nhịp đọc chậm: AICH - HÖRN - CHEN. Đuôi '-chen' → 100% là 'das'!",
        "image_query": "squirrel tree park autumn",
        "tags": ["động vật", "phát âm", "B1"]
    },
    {
        "word": "Apotheke",
        "article": "die",
        "plural": "die Apotheken",
        "part_of_speech": "Danh từ",
        "ipa": "/apoˈteːkə/",
        "level": "A1",
        "meaning_vi": "hiệu thuốc, nhà thuốc",
        "meaning_en": "pharmacy",
        "breakdown": "Gốc Hy Lạp 'apotheke' (kho lưu trữ thuốc).",
        "examples": [
            {
                "de": "Diese Medizin bekommen Sie nur in der Apotheke.",
                "vi": "Loại thuốc này bạn chỉ mua được ở hiệu thuốc thôi."
            },
            {
                "de": "Die Apotheke an der Ecke hat heute bis 20 Uhr geöffnet.",
                "vi": "Hiệu thuốc ở góc phố hôm nay mở cửa đến 20 giờ."
            }
        ],
        "mnemonic": "Ở Đức hiệu thuốc có biểu tượng chữ A màu đỏ rất to! Đuôi '-e' → 'die Apotheke'. Đọc nhấn ở âm 'tê': a-po-TÊ-kờ.",
        "image_query": "pharmacy medicine counter",
        "tags": ["sức khỏe", "nơi chốn", "A1"]
    },
    {
        "word": "Überraschung",
        "article": "die",
        "plural": "die Überraschungen",
        "part_of_speech": "Danh từ",
        "ipa": "/yːbɐˈʁaʃʊŋ/",
        "level": "A2",
        "meaning_vi": "sự bất ngờ, điều ngạc nhiên",
        "meaning_en": "surprise",
        "breakdown": "über- (vượt qua) + rasch (nhanh chóng) + -ung → điều ập đến nhanh khiến ta bất ngờ.",
        "examples": [
            {
                "de": "Was für eine schöne Überraschung!",
                "vi": "Thật là một bất ngờ tuyệt vời!"
            },
            {
                "de": "Wir planen eine kleine Überraschung für ihren Geburtstag.",
                "vi": "Chúng tôi đang chuẩn bị một bất ngờ nhỏ cho sinh nhật cô ấy."
            }
        ],
        "mnemonic": "'rasch' nghĩa là nhanh! Cái gì đến quá nhanh vượt dự tính là BẤT NGỜ! Đuôi '-ung' → 'die Überraschung'.",
        "image_query": "gift box surprise ribbon",
        "tags": ["cảm xúc", "lễ hội", "A2"]
    },
    {
        "word": "Verabredung",
        "article": "die",
        "plural": "die Verabredungen",
        "part_of_speech": "Danh từ",
        "ipa": "/fɛɐ̯ˈʔapʁeːdʊŋ/",
        "level": "A2",
        "meaning_vi": "cuộc hẹn",
        "meaning_en": "appointment, date, arrangement",
        "breakdown": "ver- + abreden (bàn bạc hẹn trước, từ reden = nói chuyện) + -ung.",
        "examples": [
            {
                "de": "Ich habe heute Nachmittag eine Verabredung zum Kaffee.",
                "vi": "Chiều nay tôi có một cuộc hẹn đi uống cà phê."
            },
            {
                "de": "Leider muss ich unsere Verabredung verschieben.",
                "vi": "Tiếc quá, tôi phải dời cuộc hẹn của chúng ta lại rồi."
            }
        ],
        "mnemonic": "Thấy gốc 'rede' (nói chuyện) bên trong không? Hai người nói chuyện chốt lịch với nhau tạo thành CUỘC HẸN! Đuôi '-ung' → 'die'. (Hẹn bác sĩ hay dùng 'der Termin', hẹn bạn bè dùng 'die Verabredung').",
        "image_query": "friends meeting cafe coffee",
        "tags": ["giao tiếp", "thời gian", "A2"]
    },
    {
        "word": "Lebensmittel",
        "article": "die (số nhiều)",
        "plural": "die Lebensmittel",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈleːbn̩sˌmɪtl̩/",
        "level": "A1",
        "meaning_vi": "thực phẩm, đồ ăn thức uống",
        "meaning_en": "groceries, food",
        "breakdown": "Leben (cuộc sống) + -s- + Mittel (phương tiện) → những thứ nuôi sống con người.",
        "examples": [
            {
                "de": "Frische Lebensmittel kaufe ich am liebsten auf dem Markt.",
                "vi": "Thực phẩm tươi tôi thích mua nhất ở chợ."
            },
            {
                "de": "In diesem Geschäft gibt es viele asiatische Lebensmittel.",
                "vi": "Ở cửa hàng này có rất nhiều thực phẩm châu Á."
            }
        ],
        "mnemonic": "'Leben' (sự sống) + 'Mittel' (phương tiện) = phương tiện để sống = Thực phẩm! Từ này thường dùng ở dạng số nhiều 'die Lebensmittel'.",
        "image_query": "fresh vegetables fruits market",
        "tags": ["ẩm thực", "mua sắm", "A1"]
    },
    {
        "word": "Schnecke",
        "article": "die",
        "plural": "die Schnecken",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃnɛkə/",
        "level": "A2",
        "meaning_vi": "con ốc sên (hoặc bánh cuộn tròn)",
        "meaning_en": "snail (also cinnamon swirl pastry)",
        "breakdown": "Chỉ loài ốc sên hoặc đồ vật xoắn tròn như vỏ ốc (Zimtschnecke = bánh cuộn quế).",
        "examples": [
            {
                "de": "Nach dem Regen sieht man viele Schnecken auf dem Weg.",
                "vi": "Sau cơn mưa người ta thấy nhiều ốc sên trên đường."
            },
            {
                "de": "Ich nehme eine Zimtschnecke zum Kaffee, bitte.",
                "vi": "Cho tôi một chiếc bánh cuộn quế ăn cùng cà phê nhé."
            }
        ],
        "mnemonic": "Vui cực: người Đức gọi bánh cuộn quế là 'Zimtschnecke' (ốc sên quế) vì hình xoắn ốc của nó! Đuôi '-e' → 'die Schnecke'.",
        "image_query": "snail leaf garden close up",
        "tags": ["động vật", "ẩm thực", "A2"]
    },
    {
        "word": "Flugzeug",
        "article": "das",
        "plural": "die Flugzeuge",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈfluːkˌtsɔɪ̯k/",
        "level": "A1",
        "meaning_vi": "máy bay",
        "meaning_en": "airplane",
        "breakdown": "Flug (bay) + Zeug (đồ vật, công cụ) → thiết bị biết bay!",
        "examples": [
            {
                "de": "Das Flugzeug landet pünktlich in Frankfurt.",
                "vi": "Máy bay hạ cánh đúng giờ tại Frankfurt."
            },
            {
                "de": "Ich sitze im Flugzeug am liebsten am Fenster.",
                "vi": "Trên máy bay tôi thích ngồi cạnh cửa sổ nhất."
            }
        ],
        "mnemonic": "Mẹo từ ghép '-zeug': 'das Zeug' là đồ vật/công cụ! Vậy: Flug-zeug (đồ bay = máy bay), Fahr-zeug (đồ chạy = xe cộ), Spiel-zeug (đồ chơi). Tất cả đều dùng 'das'!",
        "image_query": "airplane flying clouds sky",
        "tags": ["giao thông", "du lịch", "A1"]
    },
    {
        "word": "Spielzeug",
        "article": "das",
        "plural": "die Spielzeuge",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈʃpiːlˌtsɔɪ̯k/",
        "level": "A1",
        "meaning_vi": "đồ chơi",
        "meaning_en": "toy",
        "breakdown": "spielen (chơi) + Zeug (đồ vật) → đồ để chơi.",
        "examples": [
            {
                "de": "Im Kinderzimmer liegt überall buntes Spielzeug.",
                "vi": "Trong phòng trẻ em bày đầy đồ chơi sặc sỡ."
            },
            {
                "de": "Dieses Holzspielzeug ist umweltfreundlich.",
                "vi": "Món đồ chơi bằng gỗ này rất thân thiện với môi trường."
            }
        ],
        "mnemonic": "Nhớ bộ ba '-zeug' siêu dễ: Spielzeug (đồ chơi), Werkzeug (dụng cụ), Flugzeug (máy bay) — 100% mang giống trung 'das'!",
        "image_query": "wooden kids toys colorful",
        "tags": ["đồ vật", "gia đình", "A1"]
    },
    {
        "word": "Geduld",
        "article": "die",
        "plural": "— (không đếm được)",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈdʊlt/",
        "level": "B1",
        "meaning_vi": "sự kiên nhẫn",
        "meaning_en": "patience",
        "breakdown": "Liên quan đến 'dulden' (chịu đựng bình tĩnh).",
        "examples": [
            {
                "de": "Beim Sprachenlernen braucht man viel Geduld.",
                "vi": "Khi học ngoại ngữ, bạn cần rất nhiều sự kiên nhẫn."
            },
            {
                "de": "Hab ein bisschen Geduld, es dauert nicht mehr lange!",
                "vi": "Hãy kiên nhẫn một chút nhé, sắp xong rồi!"
            }
        ],
        "mnemonic": "Âm cuối 'd' đọc thành 't' cứng: Gơ-ĐULT. Nhớ câu thần chú: 'Geduld bringt Rosen' (Kiên nhẫn sẽ mang lại hoa hồng). Giống: 'die Geduld'.",
        "image_query": "zen stones calm patience",
        "tags": ["tính cách", "học tập", "B1"]
    },
    {
        "word": "Sonnenschein",
        "article": "der",
        "plural": "—",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈzɔnənˌʃaɪ̯n/",
        "level": "A2",
        "meaning_vi": "ánh nắng mặt trời",
        "meaning_en": "sunshine",
        "breakdown": "Sonne (mặt trời) + -n- + Schein (ánh sáng, sự chiếu rọi) → ánh sáng mặt trời.",
        "examples": [
            {
                "de": "Bei diesem herrlichen Sonnenschein gehen wir an den See.",
                "vi": "Dưới ánh nắng tuyệt đẹp thế này, mình ra hồ chơi đi!"
            },
            {
                "de": "Warmer Sonnenschein hebt sofort meine Laune.",
                "vi": "Ánh nắng ấm áp làm tâm trạng tôi vui lên ngay lập tức."
            }
        ],
        "mnemonic": "Giống hệt tiếng Anh 'sunshine': Sonne (sun) + Schein (shine)! Giống đi theo 'der Schein' → 'der Sonnenschein'.",
        "image_query": "sunshine golden hour forest",
        "tags": ["thiên nhiên", "thời tiết", "A2"]
    },
    {
        "word": "Heimat",
        "article": "die",
        "plural": "die Heimaten",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈhaɪ̯maːt/",
        "level": "B1",
        "meaning_vi": "quê hương, nơi chốn thân thương",
        "meaning_en": "homeland, home",
        "breakdown": "Heim (nhà, tổ ấm) + -at → nơi mình gắn bó thuộc về.",
        "examples": [
            {
                "de": "Auch weit weg vergisst man seine Heimat nicht.",
                "vi": "Dù đi xa đến đâu, người ta cũng không quên quê hương mình."
            },
            {
                "de": "Für mich ist Heimat dort, wo meine Familie ist.",
                "vi": "Với tôi, quê hương là nơi có gia đình mình."
            }
        ],
        "mnemonic": "'Heim' là tổ ấm (home), 'Heimat' còn sâu sắc hơn — là quê hương, nguồn cội. Giống: 'die Heimat' (như hình ảnh người mẹ quê hương).",
        "image_query": "hometown peaceful countryside hills",
        "tags": ["văn hóa", "cảm xúc", "B1"]
    },
    {
        "word": "mitbringen",
        "article": "",
        "plural": "bringt mit · brachte mit · hat mitgebracht",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈmɪtˌbʁɪŋən/",
        "level": "A1",
        "meaning_vi": "mang theo (đến cho ai đó)",
        "meaning_en": "to bring along",
        "breakdown": "mit- (cùng với) + bringen (mang, đem) → mang cùng theo tới nơi.",
        "examples": [
            {
                "de": "Kannst du zur Party etwas Musik mitbringen?",
                "vi": "Bạn có thể mang theo ít nhạc tới bữa tiệc không?"
            },
            {
                "de": "Ich habe dir frische Blumen mitgebracht.",
                "vi": "Tôi có mang theo hoa tươi tặng bạn đây."
            }
        ],
        "mnemonic": "Nhớ cặp đôi hay nhầm: 'mitbringen' = mang TỚI chỗ người nói/điểm hẹn; 'mitnehmen' = mang ĐI theo mình lúc rời đi. Động từ tách nên 'mit' nhảy ra cuối câu!",
        "image_query": "bringing flowers gift friends",
        "tags": ["động từ tách", "giao tiếp", "A1"]
    },
    {
        "word": "einladen",
        "article": "",
        "plural": "lädt ein · lud ein · hat eingeladen",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈaɪ̯nˌlaːdn̩/",
        "level": "A1",
        "meaning_vi": "mời (dự tiệc, ăn uống, đến nhà)",
        "meaning_en": "to invite",
        "breakdown": "ein- (vào trong) + laden (mời/chất lên) → mời vào nhà.",
        "examples": [
            {
                "de": "Ich lade dich herzlich zu meiner Geburtstagsfeier ein.",
                "vi": "Tôi trân trọng mời bạn đến dự tiệc sinh nhật của tôi."
            },
            {
                "de": "Danke, dass du uns zum Abendessen eingeladen hast!",
                "vi": "Cảm ơn bạn đã mời chúng tôi ăn tối nhé!"
            }
        ],
        "mnemonic": "Ở Đức câu 'Ich lade dich ein!' vừa có nghĩa 'Tôi mời bạn đến chơi', vừa có nghĩa 'Hôm nay tôi trả tiền khao bạn đấy!' Lưu ý biến âm ngôi thứ 3: er/sie LÄDT ein.",
        "image_query": "dinner party invitation friends",
        "tags": ["động từ tách", "giao tiếp", "A1"]
    },
    {
        "word": "aufstehen",
        "article": "",
        "plural": "steht auf · stand auf · ist aufgestanden",
        "part_of_speech": "Động từ (tách)",
        "ipa": "/ˈaʊ̯fˌʃteːən/",
        "level": "A1",
        "meaning_vi": "thức dậy (ra khỏi giường), đứng lên",
        "meaning_en": "to get up, to stand up",
        "breakdown": "auf- (lên) + stehen (đứng) → đứng dậy, bước ra khỏi giường.",
        "examples": [
            {
                "de": "In der Woche stehe ich immer um sechs Uhr dreißig auf.",
                "vi": "Trong tuần tôi luôn thức dậy lúc 6 giờ 30."
            },
            {
                "de": "Bist du heute früh aufgestanden?",
                "vi": "Hôm nay bạn dậy sớm thế à?"
            }
        ],
        "mnemonic": "Phân biệt rõ: 'aufwachen' = mở mắt tỉnh (còn nằm), 'aufstehen' = đứng dậy bước xuống giường! Thì quá khứ đi với 'sein': ist aufgestanden.",
        "image_query": "getting up morning stretch bedroom",
        "tags": ["động từ tách", "hằng ngày", "A1"]
    },
    {
        "word": "Schokolade",
        "article": "die",
        "plural": "die Schokoladen",
        "part_of_speech": "Danh từ",
        "ipa": "/ʃokoˈlaːdə/",
        "level": "A1",
        "meaning_vi": "sô-cô-la",
        "meaning_en": "chocolate",
        "breakdown": "Gốc Nahuatl 'xocolatl' → du nhập vào tiếng Đức.",
        "examples": [
            {
                "de": "Dunkle Schokolade schmeckt mir am besten.",
                "vi": "Sô-cô-la đen là hợp khẩu vị của tôi nhất."
            },
            {
                "de": "Im Winter trinke ich gern eine heiße Schokolade.",
                "vi": "Mùa đông tôi thích uống một ly sô-cô-la nóng."
            }
        ],
        "mnemonic": "'Sch' đọc là 'sh', nhấn âm 'la': shô-kô-LA-đờ. Đuôi '-e' → 'die Schokolade'.",
        "image_query": "dark chocolate bar cocoa",
        "tags": ["ẩm thực", "A1"]
    },
    {
        "word": "Wunsch",
        "article": "der",
        "plural": "die Wünsche",
        "part_of_speech": "Danh từ",
        "ipa": "/vʊnʃ/",
        "level": "A2",
        "meaning_vi": "điều ước, mong muốn",
        "meaning_en": "wish, desire",
        "breakdown": "Liên quan đến động từ 'wünschen' (ước, chúc).",
        "examples": [
            {
                "de": "Wenn eine Sternschnuppe fällt, hat man einen Wunsch frei.",
                "vi": "Khi có sao băng rơi, ta được ước một điều ước."
            },
            {
                "de": "Mein größter Wunsch ist eine Weltreise.",
                "vi": "Mong muốn lớn nhất của tôi là một chuyến du lịch vòng quanh thế giới."
            }
        ],
        "mnemonic": "'Wunsch' nghe gần giống 'wish' (âm u ngắn: VUN-sh). Số nhiều thêm umlaut thành 'die Wünsche'. Giống: 'der Wunsch'.",
        "image_query": "shooting star night sky wish",
        "tags": ["cảm xúc", "A2"]
    },
    {
        "word": "fälschlicherweise",
        "article": "",
        "plural": "— (trạng từ)",
        "part_of_speech": "Trạng từ",
        "ipa": "/ˈfɛlʃlɪçɐˌvaɪ̯zə/",
        "level": "B1",
        "meaning_vi": "một cách sai lầm, do nhầm lẫn, lầm tưởng",
        "meaning_en": "erroneously, mistakenly, falsely",
        "breakdown": "falsch (sai) + biến âm ä + -licherweise (một cách... theo kiểu đó).",
        "examples": [
            {
                "de": "Ich habe fälschlicherweise den falschen Zug genommen.",
                "vi": "Tôi đã đi nhầm tàu một cách sai sót."
            },
            {
                "de": "Sein Name wurde fälschlicherweise mit 't' statt 'd' geschrieben.",
                "vi": "Tên của anh ấy đã bị viết nhầm bằng chữ 't' thay vì chữ 'd'."
            }
        ],
        "mnemonic": "Chú ý chính tả hay bị viết sai thành 'falschlichweise'! Phải có umlaut 'fälsch-' và âm nối '-er-' ở giữa: fälsch + lich + er + weise.",
        "image_query": "wrong turn sign mistake error",
        "tags": ["trạng từ", "chính tả", "B1"]
    },
    {
        "word": "möglicherweise",
        "article": "",
        "plural": "— (trạng từ)",
        "part_of_speech": "Trạng từ",
        "ipa": "/ˈmøːklɪçɐˌvaɪ̯zə/",
        "level": "B1",
        "meaning_vi": "có lẽ, có khả năng là",
        "meaning_en": "possibly, perhaps",
        "breakdown": "möglich (có thể) + -erweise (hậu tố tạo trạng từ: theo cách...).",
        "examples": [
            {
                "de": "Möglicherweise regnet es heute Nachmittag.",
                "vi": "Có lẽ chiều nay trời sẽ mưa."
            },
            {
                "de": "Er hat den Termin möglicherweise vergessen.",
                "vi": "Có khả năng anh ấy đã quên cuộc hẹn rồi."
            }
        ],
        "mnemonic": "Bộ đôi trạng từ '-erweise' cực hay dùng ở B1: möglich (có thể) → möglicherweise (có lẽ). Nhớ luôn đứng với âm 'er' trước 'weise'!",
        "image_query": "question mark clouds thinking",
        "tags": ["trạng từ", "B1"]
    },
    {
        "word": "normalerweise",
        "article": "",
        "plural": "— (trạng từ)",
        "part_of_speech": "Trạng từ",
        "ipa": "/nɔʁˈmaːlɐˌvaɪ̯zə/",
        "level": "A2",
        "meaning_vi": "thông thường, bình thường thì",
        "meaning_en": "normally, usually",
        "breakdown": "normal (bình thường) + -erweise (theo cách thông thường).",
        "examples": [
            {
                "de": "Normalerweise stehe ich um sieben Uhr auf.",
                "vi": "Thông thường tôi thức dậy lúc 7 giờ."
            },
            {
                "de": "Der Bus kommt normalerweise pünktlich.",
                "vi": "Thông thường xe buýt đến rất đúng giờ."
            }
        ],
        "mnemonic": "'normal' + '-erweise' = thông thường! Khi đứng đầu câu, động từ phải đứng ngay sau nó: 'Normalerweise + Động từ + Chủ ngữ'.",
        "image_query": "daily routine morning coffee clock",
        "tags": ["trạng từ", "hằng ngày", "A2"]
    },
    {
        "word": "glücklicherweise",
        "article": "",
        "plural": "— (trạng từ)",
        "part_of_speech": "Trạng từ",
        "ipa": "/ˈɡlʏklɪçɐˌvaɪ̯zə/",
        "level": "B1",
        "meaning_vi": "may mắn thay, thật may là",
        "meaning_en": "fortunately, luckily",
        "breakdown": "glücklich (may mắn, hạnh phúc) + -erweise.",
        "examples": [
            {
                "de": "Glücklicherweise habe ich meinen Schlüssel wiedergefunden.",
                "vi": "May mắn thay tôi đã tìm lại được chìa khóa của mình."
            },
            {
                "de": "Es hat geregnet, aber glücklicherweise hatte ich einen Schirm dabei.",
                "vi": "Trời đã mưa, nhưng thật may là tôi có mang theo ô."
            }
        ],
        "mnemonic": "Nhớ cụm từ 'glücklich' (hạnh phúc/may mắn) + '-erweise'. Đối nghĩa của nó là 'unglücklicherweise' hoặc 'leider' (tiếc thay).",
        "image_query": "four leaf clover lucky green",
        "tags": ["trạng từ", "B1"]
    },
    {
        "word": "selbstverständlich",
        "article": "",
        "plural": "— (tính từ / trạng từ)",
        "part_of_speech": "Tính từ / Trạng từ",
        "ipa": "/ˈzɛlpstfɛɐ̯ˌʃtɛntlɪç/",
        "level": "B1",
        "meaning_vi": "đương nhiên rồi, tất nhiên, hiển nhiên",
        "meaning_en": "of course, self-evident",
        "breakdown": "selbst (tự bản thân) + verständlich (dễ hiểu, từ verstehen) → tự thân nó đã dễ hiểu = đương nhiên!",
        "examples": [
            {
                "de": "Kannst du mir kurz helfen? — Ja, selbstverständlich!",
                "vi": "Bạn giúp mình một chút được không? — Ừ, đương nhiên rồi!"
            },
            {
                "de": "Für ihn ist Pünktlichkeit selbstverständlich.",
                "vi": "Với anh ấy, sự đúng giờ là điều hiển nhiên."
            }
        ],
        "mnemonic": "Từ dài nhưng tách làm đôi rất gọn: 'selbst' (tự) + 'verständlich' (hiểu được). Dùng để trả lời 'Tất nhiên rồi!' nghe cực kỳ lịch sự và tự nhiên.",
        "image_query": "thumbs up agreement smiling",
        "tags": ["giao tiếp", "B1"]
    },
    {
        "word": "wahrscheinlich",
        "article": "",
        "plural": "wahrscheinlicher · am wahrscheinlichsten",
        "part_of_speech": "Tính từ / Trạng từ",
        "ipa": "/vaːɐ̯ˈʃaɪ̯nlɪç/",
        "level": "A2",
        "meaning_vi": "có lẽ, rất có thể, khả năng cao",
        "meaning_en": "probably, likely",
        "breakdown": "wahr (đúng, thật) + schein (có vẻ) + -lich → có vẻ đúng = có lẽ.",
        "examples": [
            {
                "de": "Wir fahren wahrscheinlich am Wochenende ans Meer.",
                "vi": "Cuối tuần có lẽ chúng tôi sẽ đi biển."
            },
            {
                "de": "Das ist sehr wahrscheinlich die richtige Lösung.",
                "vi": "Đó rất có thể là đáp án đúng."
            }
        ],
        "mnemonic": "Nhớ chữ 'h' câm sau chữ 'a' trong 'wahr-' (kéo dài âm a: VA-shain-lịch). Ghép từ: 'wahr' (thật) + 'scheinlich' (có vẻ).",
        "image_query": "weather forecast sunny clouds",
        "tags": ["trạng từ", "A2"]
    },
    {
        "word": "eigentlich",
        "article": "",
        "plural": "—",
        "part_of_speech": "Tính từ / Trạng từ",
        "ipa": "/ˈaɪ̯ɡn̩tlɪç/",
        "level": "A2",
        "meaning_vi": "thật ra, thực chất, vốn dĩ",
        "meaning_en": "actually, originally",
        "breakdown": "eigen (riêng, bản chất) + -t- + -lich → thuộc về bản chất thực sự.",
        "examples": [
            {
                "de": "Eigentlich wollte ich heute früh schlafen gehen.",
                "vi": "Thật ra hôm nay tôi định đi ngủ sớm."
            },
            {
                "de": "Wie heißt du eigentlich?",
                "vi": "À mà tên bạn là gì nhỉ?"
            }
        ],
        "mnemonic": "Từ đệm người Đức nói nhiều nhất mỗi ngày! Dùng để chuyển ý nhẹ nhàng ('Thật ra thì...') hoặc hỏi thăm tự nhiên ('À mà...').",
        "image_query": "conversation cafe talking",
        "tags": ["giao tiếp", "A2"]
    },
    {
        "word": "tatsächlich",
        "article": "",
        "plural": "—",
        "part_of_speech": "Tính từ / Trạng từ",
        "ipa": "/ˈtaːtzɛçlɪç/",
        "level": "B1",
        "meaning_vi": "thực sự, quả thật vậy",
        "meaning_en": "actually, in fact, really",
        "breakdown": "Tatsache (sự thật, từ Tat + Sache) + biến âm ä + -lich → đúng với sự thật.",
        "examples": [
            {
                "de": "Er hat das Problem tatsächlich allein gelöst!",
                "vi": "Anh ấy thực sự đã tự mình giải quyết được vấn đề đó!"
            },
            {
                "de": "Ist das tatsächlich wahr?",
                "vi": "Chuyện đó có thật sự đúng như vậy không?"
            }
        ],
        "mnemonic": "Nhớ gốc 'die Tatsache' (sự thật) → 'tatsächlich' (thực sự, có umlaut 'ä' và hai chữ 'ch': tát-ZÉCH-lịch).",
        "image_query": "magnifying glass fact check",
        "tags": ["trạng từ", "B1"]
    },
    {
        "word": "Entscheidung",
        "article": "die",
        "plural": "die Entscheidungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ɛntˈʃaɪ̯dʊŋ/",
        "level": "B1",
        "meaning_vi": "quyết định, sự quyết định",
        "meaning_en": "decision",
        "breakdown": "entscheiden (quyết định, tách biệt lựa chọn) + -ung (danh từ hóa).",
        "examples": [
            {
                "de": "Das war eine sehr wichtige Entscheidung für meine Zukunft.",
                "vi": "Đó là một quyết định rất quan trọng cho tương lai của tôi."
            },
            {
                "de": "Ich muss heute eine Entscheidung treffen.",
                "vi": "Hôm nay tôi phải đưa ra một quyết định."
            }
        ],
        "mnemonic": "Nhớ cụm cố định hay thi B1: 'eine Entscheidung TREFFEN' (đưa ra quyết định, dùng động từ treffen chứ không dùng machen!). Đuôi '-ung' → 'die'.",
        "image_query": "crossroads signpost decision direction",
        "tags": ["tư duy", "B1"]
    },
    {
        "word": "Verantwortung",
        "article": "die",
        "plural": "die Verantwortungen",
        "part_of_speech": "Danh từ",
        "ipa": "/fɛɐ̯ˈʔantvɔʁtʊŋ/",
        "level": "B1",
        "meaning_vi": "trách nhiệm",
        "meaning_en": "responsibility",
        "breakdown": "ver- + Antwort (câu trả lời) + -ung → khả năng đứng ra trả lời cho việc mình làm = trách nhiệm.",
        "examples": [
            {
                "de": "Eltern tragen viel Verantwortung für ihre Kinder.",
                "vi": "Cha mẹ gánh vác nhiều trách nhiệm đối với con cái."
            },
            {
                "de": "Er übernimmt gern Verantwortung im Team.",
                "vi": "Anh ấy sẵn lòng nhận trách nhiệm trong nhóm."
            }
        ],
        "mnemonic": "Thấy chữ 'Antwort' (câu trả lời) nằm giữa không? Có trách nhiệm là dám đứng ra 'trả lời' cho hành động của mình! Đuôi '-ung' → 'die'.",
        "image_query": "teamwork hands trust support",
        "tags": ["công việc", "B1"]
    },
    {
        "word": "Erfahrung",
        "article": "die",
        "plural": "die Erfahrungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ɛɐ̯ˈfaːʁʊŋ/",
        "level": "B1",
        "meaning_vi": "kinh nghiệm, trải nghiệm",
        "meaning_en": "experience",
        "breakdown": "erfahren (trải qua, biết được; gốc fahren = đi qua) + -ung.",
        "examples": [
            {
                "de": "Das Praktikum war eine wertvolle Erfahrung.",
                "vi": "Kỳ thực tập đó là một trải nghiệm quý giá."
            },
            {
                "de": "Haben Sie schon Erfahrung in diesem Bereich?",
                "vi": "Bạn đã có kinh nghiệm trong lĩnh vực này chưa?"
            }
        ],
        "mnemonic": "Đi nhiều ('fahren') thì mới có trải nghiệm ('Erfahrung')! Chữ 'h' câm kéo dài âm 'a': e-FA-rung. Đuôi '-ung' → 'die'.",
        "image_query": "compass notebook journey experience",
        "tags": ["công việc", "B1"]
    },
    {
        "word": "Herausforderung",
        "article": "die",
        "plural": "die Herausforderungen",
        "part_of_speech": "Danh từ",
        "ipa": "/hɛˈʁaʊ̯sˌfɔʁdəʁʊŋ/",
        "level": "B1",
        "meaning_vi": "thử thách, thách thức",
        "meaning_en": "challenge",
        "breakdown": "heraus (ra ngoài) + fordern (đòi hỏi, thách thức) + -ung.",
        "examples": [
            {
                "de": "Deutsch zu lernen ist eine spannende Herausforderung.",
                "vi": "Học tiếng Đức là một thử thách đầy thú vị."
            },
            {
                "de": "Wir nehmen diese Herausforderung gern an.",
                "vi": "Chúng tôi vui vẻ đón nhận thử thách này."
            }
        ],
        "mnemonic": "Từ nhìn dài nhưng tách 3 khúc rất dễ đọc: Her-aus + forder + ung. Đuôi '-ung' → 100% là 'die'!",
        "image_query": "mountain climber summit challenge",
        "tags": ["công việc", "học tập", "B1"]
    },
    {
        "word": "Gelegenheit",
        "article": "die",
        "plural": "die Gelegenheiten",
        "part_of_speech": "Danh từ",
        "ipa": "/ɡəˈleːɡn̩haɪ̯t/",
        "level": "B1",
        "meaning_vi": "cơ hội, dịp thuận lợi",
        "meaning_en": "opportunity, occasion",
        "breakdown": "gelegen (nằm ở vị trí thuận tiện) + -heit (danh từ hóa).",
        "examples": [
            {
                "de": "Bei dieser Gelegenheit möchte ich dir herzlich danken.",
                "vi": "Nhân dịp này tôi muốn gửi lời cảm ơn chân thành tới bạn."
            },
            {
                "de": "Nutze die Gelegenheit, jeden Tag ein wenig zu sprechen!",
                "vi": "Hãy tận dụng cơ hội luyện nói một chút mỗi ngày!"
            }
        ],
        "mnemonic": "Đuôi '-heit' → chắc chắn là 'die'! Chú ý không có chữ 'h' câm ở 'gelegen', chỉ có ở '-heit'.",
        "image_query": "golden key door opportunity",
        "tags": ["giao tiếp", "B1"]
    },
    {
        "word": "Buchhandlung",
        "article": "die",
        "plural": "die Buchhandlungen",
        "part_of_speech": "Danh từ",
        "ipa": "/ˈbuːxˌhandlʊŋ/",
        "level": "A1",
        "meaning_vi": "hiệu sách, cửa hàng sách",
        "meaning_en": "bookstore",
        "breakdown": "Buch (quyển sách) + Handlung (cửa hàng buôn bán, từ handeln) → cửa hàng bán sách.",
        "examples": [
            {
                "de": "In der Buchhandlung neben dem Bahnhof kaufe ich gern Romane.",
                "vi": "Ở hiệu sách cạnh nhà ga tôi thích mua tiểu thuyết."
            },
            {
                "de": "Gibt es hier in der Nähe eine gute Buchhandlung?",
                "vi": "Gần đây có hiệu sách nào hay không?"
            }
        ],
        "mnemonic": "Cửa hàng bán sách là 'die Buchhandlung' (đuôi '-ung' nên là 'die', khác với 'das Buch'!).",
        "image_query": "cozy bookstore shelves books",
        "tags": ["mua sắm", "nơi chốn", "A1"]
    }
]


def _normalize_umlauts(text: str) -> str:
    """Normalize German umlauts and ß for tolerant matching."""
    text = unicodedata.normalize("NFC", text).strip().lower()
    replacements = {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "ß": "ss",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text


def _strip_diacritics_simple(text: str) -> str:
    """Fold ä/ö/ü/ß to a/o/u/ss so typos omitting umlauts match closely."""
    text = unicodedata.normalize("NFC", text).strip().lower()
    for k, v in {"ä": "a", "ö": "o", "ü": "u", "ß": "ss"}.items():
        text = text.replace(k, v)
    return text


def _apply_german_typo_fixes(text: str) -> str:
    """Normalize common German spelling slips before fuzzy scoring."""
    s = _strip_diacritics_simple(text)
    s = re.sub(r"lichweise$", "licherweise", s)
    s = re.sub(r"lichkeite$", "lichkeit", s)
    s = re.sub(r"schafft$", "schaft", s)
    s = re.sub(r"unng$", "ung", s)
    return s


def strip_article(raw_query: str) -> tuple[str, str]:
    """Extract optional leading der/die/das from a query."""
    cleaned = re.sub(r"\s+", " ", raw_query.strip())
    match = re.match(r"^(der|die|das|ein|eine)\s+(.+)$", cleaned, flags=re.IGNORECASE)
    if match:
        return match.group(1).lower(), match.group(2).strip()
    return "", cleaned


def find_curated_word(raw_query: str) -> Optional[Dict]:
    """Find a word in CURATED_DICTIONARY by exact, case-insensitive, or ae/oe/ue-equivalent match."""
    _, bare = strip_article(raw_query)
    if not bare:
        return None
    bare_lower = unicodedata.normalize("NFC", bare).lower()
    bare_ascii = _normalize_umlauts(bare)

    for entry in CURATED_DICTIONARY:
        w = entry["word"]
        if unicodedata.normalize("NFC", w).lower() == bare_lower:
            return dict(entry)
    for entry in CURATED_DICTIONARY:
        w = entry["word"]
        if _normalize_umlauts(w) == bare_ascii:
            return dict(entry)
    return None


def suggest_curated_words(raw_query: str, max_results: int = 5) -> List[Tuple[str, float]]:
    """Return ranked (word, similarity_score) fuzzy suggestions from CURATED_DICTIONARY."""
    _, bare = strip_article(raw_query)
    if not bare:
        return []
    q_raw = unicodedata.normalize("NFC", bare).lower()
    q_simple = _strip_diacritics_simple(bare)
    q_typo = _apply_german_typo_fixes(bare)

    scored: List[Tuple[str, float]] = []
    for entry in CURATED_DICTIONARY:
        w = entry["word"]
        w_raw = unicodedata.normalize("NFC", w).lower()
        w_simple = _strip_diacritics_simple(w)

        r1 = difflib.SequenceMatcher(None, q_raw, w_raw).ratio()
        r2 = difflib.SequenceMatcher(None, q_simple, w_simple).ratio()
        r3 = difflib.SequenceMatcher(None, q_typo, w_simple).ratio()
        score = max(r1, r2, r3 * 0.98)
        if score >= 0.65:
            scored.append((w, round(score, 4)))

    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:max_results]
