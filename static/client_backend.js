/* Browser-side backend for DeutschStudio (GitHub Pages / Static Hosting mode) */

(function () {
  const KEYS = {
    words: "deutschstudio_v1_words",
    stories: "deutschstudio_v1_stories",
    quizzes: "deutschstudio_v1_quizzes",
    settings: "deutschstudio_v1_settings",
    seeded: "deutschstudio_v1_seeded",
    quizCorpusCache: "deutschstudio_v1_quiz_corpus_cache",
    quizHistory: "deutschstudio_v1_quiz_history",
  };

  const STARTER_WORDS = [
    "Krankenhaus",
    "Schmetterling",
    "Handschuh",
    "Gemütlichkeit",
    "Fernweh",
    "anfangen",
  ];

  const GENDER_SUFFIX_RULES = [
    {
      suffixes: ["ung", "heit", "keit", "schaft", "tion", "sion", "tät", "ik", "ei", "thek", "anz", "enz", "ur"],
      article: "die",
      reason: "Hầu hết danh từ kết thúc bằng hậu tố này mang giống cái 'die'.",
    },
    {
      suffixes: ["chen", "lein", "ment", "um", "tum", "zeug"],
      article: "das",
      reason: "Danh từ kết thúc bằng hậu tố này thường mang giống trung 'das'.",
    },
    {
      suffixes: ["ling", "ismus", "or", "ig", "ich", "er"],
      article: "der",
      reason: "Danh từ kết thúc bằng hậu tố này thường mang giống đực 'der' (trừ vài ngoại lệ như das Wetter, das Fenster).",
    },
  ];

  const SEPARABLE_PREFIXES = {
    zusammen: "cùng nhau, hợp lại",
    zurück: "quay lại, trở về",
    weiter: "tiếp tục",
    vorbei: "đi ngang qua",
    heraus: "ra ngoài (hướng về phía người nói)",
    herein: "vào trong (hướng về phía người nói)",
    hinaus: "ra ngoài (xa người nói)",
    nach: "theo sau, lặp lại, kiểm tra",
    auf: "mở ra, hướng lên, hoàn toàn",
    aus: "ra ngoài, hoàn tất",
    ein: "vào trong, bắt đầu",
    an: "vào, hướng tới, bật lên",
    ab: "rời đi, giảm xuống, tắt",
    mit: "cùng với",
    vor: "trước, chuẩn bị trước",
    bei: "bên cạnh, tham gia",
    los: "bắt đầu, rời ra",
    um: "xung quanh, thay đổi",
  };

  const INSEPARABLE_PREFIXES = {
    ver: "biến đổi, hoàn toàn hoặc sai lệch (KHÔNG tách, quá khứ không có ge-)",
    be: "tác động lên đối tượng (KHÔNG tách, quá khứ không có ge-)",
    ent: "tách ra, loại bỏ, bắt đầu (KHÔNG tách, quá khứ không có ge-)",
    emp: "tiếp nhận, cảm nhận (KHÔNG tách, quá khứ không có ge-)",
    er: "đạt được kết quả, hoàn thành (KHÔNG tách, quá khứ không có ge-)",
    zer: "làm vỡ, tan rã (KHÔNG tách, quá khứ không có ge-)",
    miss: "sai, thất bại (KHÔNG tách, quá khứ không có ge-)",
  };

  const COMPOUND_ROOTS = {
    krankenhaus: ["bệnh viện", "das"],
    haus: ["ngôi nhà", "das"],
    zeit: ["thời gian", "die"],
    welt: ["thế giới", "die"],
    weg: ["con đường", "der"],
    arbeit: ["công việc", "die"],
    buch: ["quyển sách", "das"],
    hand: ["bàn tay", "die"],
    kopf: ["cái đầu", "der"],
    tag: ["ban ngày, ngày", "der"],
    wasser: ["nước", "das"],
    schule: ["trường học", "die"],
    zimmer: ["căn phòng", "das"],
    platz: ["quảng trường, chỗ", "der"],
    bahn: ["tàu, đường sắt", "die"],
    wort: ["từ ngữ", "das"],
    kraft: ["sức mạnh, năng lượng", "die"],
    licht: ["ánh sáng", "das"],
    land: ["đất nước, vùng đất", "das"],
    stadt: ["thành phố", "die"],
    freund: ["người bạn", "der"],
    liebe: ["tình yêu", "die"],
    angst: ["nỗi sợ", "die"],
    glück: ["hạnh phúc, may mắn", "das"],
    geld: ["tiền bạc", "das"],
    spiel: ["trò chơi", "das"],
    musik: ["âm nhạc", "die"],
    essen: ["đồ ăn, việc ăn", "das"],
    fahrt: ["chuyến đi", "die"],
    reise: ["chuyến du lịch", "die"],
    kunst: ["nghệ thuật", "die"],
    leben: ["cuộc sống", "das"],
    mensch: ["con người", "der"],
    tier: ["động vật", "das"],
    baum: ["cái cây", "der"],
    blume: ["bông hoa", "die"],
    sonne: ["mặt trời", "die"],
    nacht: ["ban đêm", "die"],
    himmel: ["bầu trời", "der"],
    schuh: ["chiếc giày", "der"],
    zeug: ["đồ vật, dụng cụ", "das"],
    tisch: ["cái bàn", "der"],
    stuhl: ["cái ghế", "der"],
    arzt: ["bác sĩ", "der"],
    kind: ["đứa trẻ", "das"],
    mutter: ["người mẹ", "die"],
    vater: ["người cha", "der"],
    sprache: ["ngôn ngữ", "die"],
    krank: ["ốm, bệnh", ""],
    fern: ["xa xôi", ""],
    weh: ["nỗi đau, nỗi nhớ", "das"],
    schlaf: ["giấc ngủ", "der"],
    traum: ["giấc mơ", "der"],
    feuer: ["ngọn lửa", "das"],
    wind: ["ngọn gió", "der"],
    schein: ["ánh sáng, giấy tờ", "der"],
    wörter: ["các từ ngữ", ""],
    jahr: ["năm", "das"],
    uhr: ["đồng hồ, giờ", "die"],
    brot: ["bánh mì", "das"],
    kaffee: ["cà phê", "der"],
    garten: ["khu vườn", "der"],
    fenster: ["cửa sổ", "das"],
    tür: ["cánh cửa", "die"],
    straße: ["con đường phố", "die"],
    meer: ["biển", "das"],
    berg: ["ngọn núi", "der"],
    wald: ["khu rừng", "der"],
    löwe: ["con sư tử", "der"],
    hund: ["con chó", "der"],
    katze: ["con mèo", "die"],
    vogel: ["con chim", "der"],
    apfel: ["quả táo", "der"],
    auto: ["xe ô tô", "das"],
    mond: ["mặt trăng", "der"],
    stern: ["ngôi sao", "der"],
    fisch: ["con cá", "der"],
    pferd: ["con ngựa", "das"],
    bär: ["con gấu", "der"],
  };

  const STORY_CATEGORY_KEYWORDS = {
    place: [
      "haus", "bahnhof", "flughafen", "bäckerei", "bibliothek", "apotheke",
      "wohnung", "buchhandlung", "flohmarkt", "schule", "stadt", "garten",
      "meer", "wald", "berg", "zimmer", "platz", "café", "markt", "straße",
      "kirche", "museum", "hotel", "restaurant", "heimat", "land", "welt",
    ],
    food: [
      "frühstück", "brötchen", "kaffee", "erdbeere", "schokolade", "lebensmittel",
      "brot", "wasser", "apfel", "kuchen", "tee", "milch", "suppe", "essen",
      "gemüse", "obst", "käse", "bier", "wein", "saft",
    ],
    nature_animal: [
      "schmetterling", "schildkröte", "eichhörnchen", "schnecke", "löwe", "hund",
      "katze", "vogel", "fisch", "pferd", "bär", "tier", "sonnenuntergang",
      "sonnenschein", "wetter", "baum", "blume", "sonne", "mond", "stern",
      "regen", "wind", "himmel", "feuer", "biene",
    ],
    object: [
      "handschuh", "regenschirm", "schlüssel", "fahrrad", "wörterbuch", "kühlschrank",
      "staubsauger", "glühbirne", "spielzeug", "zeitung", "flugzeug", "u-bahn",
      "auto", "buch", "tisch", "stuhl", "schuh", "schirm", "zeug", "uhr",
      "fenster", "tür", "handy", "foto", "geschenk",
    ],
    person: [
      "mädchen", "nachbar", "freund", "arzt", "ärztin", "kind", "mutter",
      "vater", "mensch", "lehrer", "bruder", "schwester", "junge", "frau", "mann",
    ],
    time_event: [
      "wochenende", "geburtstag", "feierabend", "verabredung", "tag", "jahr",
      "morgen", "abend", "nacht", "urlaub", "abenteuer", "reise", "fahrt",
    ],
    feeling_abstract: [
      "gemütlichkeit", "fernweh", "traum", "hoffnung", "geduld", "freundschaft",
      "überraschung", "erinnerung", "gesundheit", "entscheidung", "verantwortung",
      "erfahrung", "herausforderung", "gelegenheit", "wissenschaft", "gedächtnis",
      "wunsch", "angst", "glück", "liebe", "aufgabe", "möglichkeit", "entschuldigung",
      "musik", "kunst", "sprache", "arbeit", "zeit", "leben", "kraft", "licht", "geld",
    ],
  };

  const STORY_ARC_ORDER = {
    time_event: 0,
    object: 1,
    food: 2,
    action: 3,
    place: 4,
    nature_animal: 5,
    person: 6,
    adjective: 7,
    feeling_abstract: 8,
    adverb: 9,
    generic_noun: 6,
  };

  const COHERENT_STORY_PLOTS = {
    alltag: {
      title_de: "Ein besonderer Tag in der Stadt",
      title_vi: "Một ngày đặc biệt trong thành phố",
      intro: {
        A1: ["Heute Morgen bin ich früh aufgestanden und wollte einen schönen Tag in der Stadt erleben.", "Sáng nay tôi dậy sớm và muốn tận hưởng một ngày thật đẹp trong thành phố."],
        A2: ["Heute hatte ich mir vorgenommen, den ganzen Tag ohne Eile in der Stadt zu verbringen.", "Hôm nay tôi tự nhủ sẽ dành cả ngày thong thả dạo chơi trong thành phố."],
        B1: ["Eigentlich sah heute alles nach einem ganz normalen Tag aus, doch schon am Morgen nahm mein Spaziergang durch die Stadt eine schöne Wendung.", "Ban đầu hôm nay trông có vẻ chỉ là một ngày bình thường, thế nhưng ngay từ buổi sáng chuyến dạo phố của tôi đã rẽ sang một hướng thật thú vị."],
      },
      outro: {
        A1: ["Am Abend ging ich müde, aber sehr glücklich wieder nach Hause.", "Đến tối, tôi trở về nhà tuy hơi mệt nhưng lòng rất vui."],
        A2: ["Als es dunkel wurde, kehrte ich zufrieden nach Hause zurück und freute mich über diesen gelungenen Tag.", "Khi trời tối dần, tôi hài lòng trở về nhà và thấy thật vui vì một ngày trọn vẹn."],
        B1: ["Als ich am späten Abend nach Hause kam, merkte ich erst, wie viele kleine Eindrücke diesen Tag so besonders gemacht hatten.", "Khi về đến nhà vào tối muộn, tôi mới nhận ra biết bao khoảnh khắc nhỏ bé đã khiến ngày hôm nay trở nên đặc biệt đến vậy."],
      },
      beats: {
        time_event: [
          ["Gerade weil {nom} so ruhig begann, wollte ich die freie Zeit richtig genießen.", "Chính vì {vi} bắt đầu thật yên ả, tôi muốn tận hưởng trọn vẹn khoảng thời gian rảnh rỗi này."],
          ["Schon seit Tagen hatte ich mich auf {akk} gefreut.", "Suốt nhiều ngày qua tôi đã háo hức mong chờ {vi}."],
        ],
        object: [
          ["Bevor ich die Tür schloss, steckte ich schnell {akk} ein, damit ich für alles bereit war.", "Trước khi khép cửa, tôi nhanh tay mang theo {vi} để sẵn sàng cho mọi tình huống."],
          ["Unterwegs fiel mir ein, dass ich {akk} zum Glück nicht zu Hause vergessen hatte.", "Trên đường đi, tôi chợt nhớ ra may sao mình đã không bỏ quên {vi} ở nhà."],
        ],
        food: [
          ["An einer kleinen Ecke hielt ich kurz an und holte mir {akk_indef} für unterwegs.", "Ở một góc phố nhỏ, tôi dừng lại một chút và mua {vi} để thưởng thức trên đường."],
          ["Wenig später bekam ich Appetit und bestellte mir {akk_indef} in einem ruhigen Lokal.", "Một lát sau thấy hơi đói, tôi ghé vào một quán yên tĩnh và gọi {vi}."],
        ],
        place: [
          ["Mein Weg führte mich direkt an {dat} vorbei, wo um diese Uhrzeit schon viel los war.", "Con đường dẫn tôi đi ngang qua {vi}, nơi giờ này đã rất nhộn nhịp."],
          ["Gegen Mittag erreichte ich {akk} und schaute mich dort neugierig um.", "Đến gần trưa, tôi tới {vi} và tò mò ngắm nhìn xung quanh."],
        ],
        nature_animal: [
          ["Nicht weit vom Gehweg entfernt entdeckte ich plötzlich {akk_indef} und blieb kurz stehen, um diesen Moment zu genießen.", "Cách lối đi không xa, tôi bất chợt bắt gặp {vi} nên dừng lại đôi chút để ngắm nhìn khoảnh khắc ấy."],
          ["Direkt unter den Bäumen zeigte sich {nom_indef}, was der ganzen Straße eine lebendige Stimmung gab.", "Ngay dưới tán cây bỗng xuất hiện {vi}, khiến cả con phố trở nên thật sinh động."],
        ],
        person: [
          ["Kurz darauf traf ich zufällig {akk_indef}, und wir unterhielten uns ein paar Minuten sehr herzlich.", "Ngay sau đó tôi tình cờ gặp {vi}, và hai người đã trò chuyện vài phút thật thân tình."],
          ["Auf einer Bank saß {nom_indef} und lächelte mir freundlich zu.", "Trên một chiếc ghế dài có {vi} đang ngồi và mỉm cười thân thiện với tôi."],
        ],
        feeling_abstract: [
          ["Als ich mich danach ans Fenster setzte und hinausschaute, spürte ich sofort {akk_indef}.", "Khi ngồi bên khung cửa sổ nhìn ra ngoài, tôi lập tức cảm nhận được {vi}."],
          ["Dieser ruhige Augenblick weckte in mir {akk_indef}, was mir noch lange im Herzen blieb.", "Khoảnh khắc yên bình ấy đã khơi dậy trong tôi {vi}, thứ cảm xúc còn đọng lại mãi trong lòng."],
        ],
        generic_noun: [
          ["Dabei spielte auch {nom} eine wichtige Rolle und passte perfekt zu meiner Stimmung.", "Trong lúc đó, {vi} cũng đóng một vai trò quan trọng và hợp với tâm trạng của tôi đến lạ."],
          ["Später erinnerte mich ein kleines Detail wieder an {akk}, und ich musste schmunzeln.", "Lát sau, một chi tiết nhỏ lại gợi cho tôi nhớ đến {vi} khiến tôi mỉm cười."],
        ],
        action: [
          ["Nach einer kurzen Pause wollte ich endlich {word}, damit der Tag richtig sinnvoll bleibt.", "Sau khi nghỉ ngơi một lát, tôi muốn {vi} ngay để một ngày trôi qua thật ý nghĩa."],
          ["Am Nachmittag konnte ich dann in aller Ruhe {word}, was mir sofort neue Energie gab.", "Đến buổi chiều, tôi mới có thể thong thả {vi}, điều đó lập tức tiếp thêm cho tôi năng lượng mới."],
        ],
        adjective: [
          ["Die ganze Atmosphäre auf dem Platz war zu dieser Zeit erstaunlich {word_lower}.", "Cả bầu không khí trên quảng trường vào lúc ấy thật {vi} đến bất ngờ."],
          ["Alles fühlte sich für einen Moment wunderbar {word_lower} und entspannt an.", "Mọi thứ trong khoảnh khắc đó bỗng trở nên thật {vi} và thư thái."],
        ],
        adverb: [
          ["Zuerst dachte ich über alles nach – und {word_lower} blieb mir dieser Nachmittag besonders klar im Gedächtnis.", "Ban đầu tôi suy nghĩ về mọi chuyện, và {vi} buổi chiều ấy đọng lại rất rõ trong trí nhớ của tôi."],
          ["{word_cap} ließ ich mir die gute Laune davon kein bisschen verderben.", "{vi_cap}, tôi chẳng để điều đó làm mất đi tâm trạng vui vẻ của mình chút nào."],
        ],
      },
    },
    reise: {
      title_de: "Wochenendausflug mit dem Zug",
      title_vi: "Chuyến đi cuối tuần bằng tàu hỏa",
      intro: {
        A1: ["Am Samstagmorgen stieg ich mit meinem kleinen Rucksack in den Zug nach Heidelberg.", "Sáng thứ Bảy, tôi mang chiếc ba lô nhỏ lên chuyến tàu đi Heidelberg."],
        A2: ["Mit einem heißen Getränk in der Hand stieg ich früh am Morgen in den Zug, um endlich eine neue Stadt zu entdecken.", "Tay cầm ly đồ uống nóng, tôi lên tàu từ sáng sớm để khám phá một thành phố mới."],
        B1: ["Noch bevor die Sonne richtig aufging, saß ich bereits am Fensterplatz meines Zuges und blickte voller Vorfreude auf die vorbeiziehende Landschaft.", "Ngay trước khi mặt trời lên hẳn, tôi đã ngồi bên cửa sổ toa tàu, háo hức ngắm nhìn phong cảnh lướt qua."],
      },
      outro: {
        A1: ["Auf der Rückfahrt war ich sicher: Diese kleine Reise vergesse ich nicht.", "Trên chuyến tàu về, tôi chắc chắn rằng mình sẽ không quên chuyến đi nhỏ này."],
        A2: ["Auf der Heimfahrt schaute ich mir noch einmal die Fotos an und wusste, dass ich bald wiederkommen möchte.", "Trên đường về nhà, tôi xem lại những bức ảnh và biết rằng mình sẽ sớm quay lại nơi này."],
        B1: ["Als der Zug abends wieder in meinen Heimatbahnhof einfuhr, fühlte sich diese kurze Auszeit fast wie ein ganzer Urlaub an.", "Khi đoàn tàu tối muộn trở về ga quê nhà, chuyến đi ngắn ngủi ấy mang lại cảm giác trọn vẹn chẳng khác nào một kỳ nghỉ dài."],
      },
      beats: {
        time_event: [
          ["Gerade weil {nom} so perfekt für einen Ausflug war, hatte ich die Fahrkarte schon Tage vorher gebucht.", "Chính vì {vi} quá lý tưởng cho một chuyến dã ngoại nên tôi đã đặt vé tàu từ mấy hôm trước."],
          ["Ich wollte {akk} nutzen, um dem Alltag kurz zu entfliehen.", "Tôi muốn tận dụng {vi} để tạm rời xa nhịp sống thường ngày một chút."],
        ],
        object: [
          ["In meinem Rucksack lag {nom} ganz oben, weil man auf Reisen nie weiß, was man braucht.", "Trong ba lô, tôi đặt {vi} ở ngay ngăn trên cùng vì đi xa chẳng biết khi nào sẽ cần tới."],
          ["Kaum angekommen, holte ich {akk} heraus und orientierte mich am Stadtplan.", "Vừa đặt chân tới nơi, tôi liền lấy {vi} ra và xem đường đi."],
        ],
        food: [
          ["Am Zielbahnhof roch es verlockend, also gönnte ich mir sofort {akk_indef} auf die Hand.", "Tại nhà ga đích đến, mùi thơm quyến rũ khiến tôi tự thưởng ngay {vi}."],
          ["Bei einer kleinen Rast auf der Altstadtterrasse probierte ich {akk_indef} aus der Region.", "Lúc nghỉ chân ở khu phố cổ, tôi thử thưởng thức {vi} đặc sản địa phương."],
        ],
        place: [
          ["Mein erster Spaziergang führte mich direkt an {dat} vorbei, wo die Straßen schon richtig lebendig waren.", "Chặng đi bộ đầu tiên đưa tôi đi ngang qua {vi}, nơi đường phố đã rất nhộn nhịp."],
          ["Später erkundete ich auch die Umgebung rund um {akk}, abseits der großen Touristenstraßen.", "Sau đó tôi còn khám phá cả khu vực quanh {vi}, tách biệt khỏi những con phố đông khách du lịch."],
        ],
        nature_animal: [
          ["Auf dem Aussichtspunkt bemerkte ich {akk_indef} und hielt diesen Anblick sofort mit der Kamera fest.", "Trên đài ngắm cảnh, tôi bắt gặp {vi} và lập tức giơ máy ảnh ghi lại khoảnh khắc đó."],
          ["Entlang des Flusses begegnete mir {nom_indef} – ein ruhiges Bild mitten auf der Reise.", "Dọc bờ sông tôi bắt gặp {vi}, tạo nên một khung cảnh thật bình yên giữa chuyến đi."],
        ],
        person: [
          ["Am Marktplatz half mir {nom_indef} freundlich weiter und gab mir einen echten Geheimtipp.", "Ở quảng trường chợ, {vi} đã nhiệt tình chỉ đường và mách cho tôi một địa điểm rất hay."],
          ["Im Zugabteil kam ich mit {dat_indef} ins Gespräch über die schönsten Ecken der Stadt.", "Trong khoang tàu, tôi bắt chuyện với {vi} về những góc đẹp nhất của thành phố."],
        ],
        feeling_abstract: [
          ["Beim Blick über die alten Dächer überkam mich plötzlich ein tiefes Gefühl von {word}.", "Khi phóng tầm mắt qua những mái nhà cổ, trong lòng tôi bỗng dâng lên cảm giác về {vi}."],
          ["Genau wegen solcher Momente voller {word} liebe ich es, neue Orte zu besuchen.", "Chính vì những khoảnh khắc tràn đầy {vi} như thế mà tôi luôn yêu thích việc đặt chân tới những vùng đất mới."],
        ],
        generic_noun: [
          ["Während der gesamten Fahrt begleitete mich der Gedanke an {akk}.", "Trong suốt chặng đường, suy nghĩ về {vi} cứ đi cùng tôi."],
          ["Am Ende hatte sogar {nom} seinen festen Platz in meinem Reisetagebuch.", "Cuối cùng thì ngay cả {vi} cũng có một vị trí riêng trong cuốn nhật ký hành trình của tôi."],
        ],
        action: [
          ["Vor der Weiterfahrt wollte ich unbedingt noch {word}, um nichts zu verpassen.", "Trước khi đi tiếp, tôi nhất định muốn {vi} để không bỏ lỡ điều gì."],
          ["Am Nachmittag hatte ich genug Zeit, um gemütlich zu {word}.", "Đến buổi chiều, tôi có đủ thời gian để thong thả {vi}."],
        ],
        adjective: [
          ["Die Stimmung in den kleinen Gassen war den ganzen Nachmittag über wunderbar {word_lower}.", "Không khí trong những con hẻm nhỏ suốt buổi chiều thật {vi}."],
          ["Besonders der Blick vom Berg wirkte unglaublich {word_lower}.", "Đặc biệt là khung cảnh nhìn từ trên núi xuống trông thật {vi}."],
        ],
        adverb: [
          ["Der Zug hatte zwar fünf Minuten Verspätung, aber {word_lower} erreichte ich mein Ziel ohne Stress.", "Dù tàu trễ năm phút, nhưng {vi} tôi vẫn đến nơi thật nhẹ nhàng không chút vội vã."],
          ["{word_cap} lief meine Planung besser, als ich es erwartet hatte.", "{vi_cap}, kế hoạch của tôi diễn ra suôn sẻ hơn cả mong đợi."],
        ],
      },
    },
    dialog: {
      title_de: "Kaffeepause mit Lukas",
      title_vi: "Giờ nghỉ cà phê cùng Lukas",
      intro: {
        A1: ["Lukas: Hallo Minh! Schön, dass du Zeit für einen Kaffee hast. Wie war dein Tag bisher?", "Lukas: Chào Minh! Vui quá hôm nay bạn rảnh đi uống cà phê. Hôm nay của bạn thế nào?"],
        A2: ["Lukas: Hallo Minh! Setz dich doch. Ich war heute schon den ganzen Morgen unterwegs – und wie lief dein Tag?", "Lukas: Chào Minh! Ngồi xuống đi. Sáng giờ mình chạy ngoài đường suốt, còn hôm nay của bạn sao rồi?"],
        B1: ["Lukas: Endlich treffen wir uns wieder, Minh! Erzähl mal ehrlich: Was hast du heute erlebt, seit wir uns das letzte Mal gesehen haben?", "Lukas: Cuối cùng tụi mình cũng gặp lại nhau rồi Minh ơi! Kể thật nghe xem hôm nay bạn đã trải qua chuyện gì nào?"],
      },
      outro: {
        A1: ["Lukas: Das klingt nach einem richtig guten Tag! Bis morgen beim Deutschkurs!", "Lukas: Nghe đúng là một ngày tuyệt vời! Hẹn gặp lại ngày mai ở lớp tiếng Đức nhé!"],
        A2: ["Lukas: Haha, genau so soll es sein! Lass uns noch einen zweiten Kaffee bestellen.", "Lukas: Haha, đúng chuẩn phải thế! Tụi mình gọi thêm ly cà phê nữa nhé."],
        B1: ["Lukas: Wenn man so aufmerksam durch den Alltag geht wie du, wird selbst ein gewöhnlicher Tag zu einer kleinen Geschichte.", "Lukas: Nếu lúc nào cũng để ý từng điều nhỏ nhặt quanh mình như bạn thì ngay cả một ngày bình thường cũng thành một câu chuyện hay."],
      },
      beats: {
        time_event: [
          ["Minh: Danke, super! Ich freue mich schon riesig auf {akk}, da habe ich endlich frei.", "Minh: Cảm ơn bạn, ổn lắm! Mình đang háo hức chờ {vi} vì lúc đó mới được nghỉ."],
          ["Lukas: Mir geht es genauso, besonders wenn {nom} vor der Tür steht.", "Lukas: Mình cũng y vậy, nhất là mỗi khi {vi} sắp đến gần."],
        ],
        object: [
          ["Minh: Stell dir vor, heute früh habe ich fast {akk} zu Hause vergessen, doch zum Glück fiel es mir noch rechtzeitig vor der Tür ein.", "Minh: Tưởng tượng xem, sáng nay mình suýt nữa để quên {vi} ở nhà, may mà vừa ra tới cửa đã nhớ ra kịp."],
          ["Lukas: Echt? Ohne {akk} gehe ich morgens gar nicht erst aus der Wohnung!", "Lukas: Thật á? Không có {vi} là buổi sáng mình chẳng bước chân ra khỏi nhà đâu!"],
        ],
        food: [
          ["Minh: Auf dem Herweg habe ich mir übrigens noch {akk_indef} geholt – willst du auch probieren?", "Minh: À trên đường tới đây mình còn mua thêm {vi}, bạn có muốn thử cùng không?"],
          ["Lukas: Oh ja, gern! Zu einer guten Unterhaltung passt {nom_indef} immer perfekt.", "Lukas: Ồ có chứ! Vừa trò chuyện vừa thưởng thức {vi} thì còn gì bằng."],
        ],
        place: [
          ["Minh: Vorhin bin ich extra einen kleinen Umweg an {dat} vorbei gegangen, weil ich noch etwas frische Luft schnappen wollte.", "Minh: Lúc nãy mình cố tình đi vòng ngang qua {vi} một chút để hít thở không khí trong lành."],
          ["Lukas: Ach wirklich? An {dat} komme ich auch fast jeden Tag vorbei.", "Lukas: À thế hả? Mình cũng gần như ngày nào cũng đi ngang qua {vi} đấy."],
        ],
        nature_animal: [
          ["Minh: Und direkt vor dem Café habe ich vorhin {akk_indef} gesehen, das sah richtig süß aus.", "Minh: Mà ngay trước quán cà phê lúc nãy mình vừa nhìn thấy {vi}, trông dễ thương cực kỳ."],
          ["Lukas: Kein Wunder bei diesem Licht – {nom_indef} fällt einem in der Stadt sofort auf.", "Lukas: Thảo nào dưới ánh nắng thế này, bắt gặp {vi} giữa phố là chú ý ngay."],
        ],
        person: [
          ["Minh: Außerdem habe ich unterwegs {akk_indef} getroffen und wir haben kurz geplaudert.", "Minh: Ngoài ra trên đường mình còn gặp {vi} và tụi mình đứng nói chuyện đôi câu."],
          ["Lukas: Wie schön! Solche spontanen Treffen mit {dat_indef} mag ich total.", "Lukas: Hay quá! Mình rất thích những lần tình cờ gặp {vi} như thế."],
        ],
        feeling_abstract: [
          ["Minh: Weißt du, in diesem Café spürt man sofort {akk_indef}, deshalb komme ich so gern hierher.", "Minh: Bạn biết không, ngồi trong quán này là cảm nhận được ngay {vi}, bảo sao mình thích tới đây thế."],
          ["Lukas: Da hast du recht – ein bisschen {word} tut nach einer langen Woche richtig gut.", "Lukas: Bạn nói chuẩn đấy, một chút {vi} sau cả tuần dài thực sự rất dễ chịu."],
        ],
        generic_noun: [
          ["Minh: Ach ja, ich wollte dich noch etwas über {akk} fragen.", "Minh: À đúng rồi, mình còn định hỏi bạn một chút về {vi}."],
          ["Lukas: Klar, mit {dat} kenne ich mich inzwischen ganz gut aus!", "Lukas: Được chứ, giờ mình cũng khá rành về {vi} rồi đấy!"],
        ],
        action: [
          ["Minh: Nachher muss ich allerdings noch schnell {word}, bevor die Geschäfte schließen.", "Minh: Nhưng lát nữa mình vẫn phải tranh thủ {vi} trước khi các cửa hàng đóng cửa."],
          ["Lukas: Wenn du willst, können wir das nach dem Kaffee zusammen {word}.", "Lukas: Nếu bạn muốn, uống xong cà phê tụi mình có thể cùng nhau {vi}."],
        ],
        adjective: [
          ["Minh: Auf jeden Fall finde ich die Stimmung hier heute richtig {word_lower}.", "Minh: Dù sao thì mình thấy không khí ở đây hôm nay thật sự rất {vi}."],
          ["Lukas: Stimmt, heute wirkt alles irgendwie besonders {word_lower}.", "Lukas: Đúng rồi, hôm nay tự dưng mọi thứ trông thật {vi}."],
        ],
        adverb: [
          ["Minh: Ich hatte heute wenig geschlafen, aber {word_lower} bin ich jetzt hellwach.", "Minh: Hôm nay mình ngủ hơi ít, nhưng {vi} bây giờ mình tỉnh táo hẳn rồi."],
          ["Lukas: {word_cap} bist du ja pünktlich hier angekommen – das zählt!", "Lukas: {vi_cap} thì bạn vẫn đến đây đúng giờ, thế là quá ổn rồi!"],
        ],
      },
    },
    lustig: {
      title_de: "Ein ziemlich chaotischer Morgen",
      title_vi: "Một buổi sáng hơi rối tung nhưng vui nhộn",
      intro: {
        A1: ["Heute Morgen lief bei mir erst mal alles ein bisschen schief, aber am Ende musste ich laut lachen.", "Sáng nay mọi chuyện ban đầu hơi rối tung một chút, nhưng cuối cùng tôi lại bật cười thành tiếng."],
        A2: ["Eigentlich sollte heute ein ganz ruhiger Tag werden, doch schon nach zehn Minuten verwandelte sich mein Morgen in eine kleine Komödie.", "Đáng ra hôm nay là một ngày yên ả, thế mà chỉ sau mười phút buổi sáng của tôi đã biến thành một vở hài kịch nho nhỏ."],
        B1: ["Manchmal plant man seinen Tag bis ins kleinste Detail, und dann beschließt das Leben, ein völlig anderes Drehbuch zu schreiben.", "Đôi khi người ta lên kế hoạch tỉ mỉ từng chút một, rồi cuộc đời lại quyết định viết ra một kịch bản hoàn toàn khác."],
      },
      outro: {
        A1: ["Am Ende war alles wieder gut, und ich hatte eine lustige Geschichte zu erzählen.", "Cuối cùng mọi chuyện đều ổn thỏa và tôi lại có một câu chuyện vui để kể."],
        A2: ["So chaotisch der Start auch war – am Ende lächelte ich und merkte, wie lebendig dieser Tag gewesen war.", "Dù khởi đầu có lộn xộn đến đâu thì cuối cùng tôi vẫn mỉm cười vì thấy ngày hôm nay thật sống động."],
        B1: ["Rückblickend war genau dieses kleine Durcheinander der Grund, warum ich mich noch jahrelang grinsend an diesen Tag erinnern werde.", "Nghĩ lại thì chính sự rối rắm nho nhỏ ấy lại là lý do khiến nhiều năm sau tôi vẫn sẽ bật cười khi nhớ về ngày hôm nay."],
      },
      beats: {
        time_event: [
          ["Schon beim Aufwachen merkte ich, dass {nom} eindeutig zu früh begonnen hatte.", "Ngay lúc tỉnh giấc tôi đã nhận ra {vi} rõ ràng bắt đầu quá sớm rồi."],
          ["Ausgerechnet für {akk} hatte ich mir den Wecker natürlich falsch gestellt.", "Đúng ngay dịp {vi} thì tôi lại đặt nhầm chuông báo thức."],
        ],
        object: [
          ["In meiner Hektik griff ich blind nach {dat} und merkte erst später, dass ich im Halbschlaf völlig falsch gegriffen hatte.", "Trong lúc cuống cuồng tôi vơ vội lấy {vi}, lát sau mới nhận ra mình ngái ngủ nên cầm nhầm mất rồi."],
          ["Halb angezogen suchte ich verzweifelt {akk}, bis mir auffiel, dass meine Suche völlig unnötig war.", "Mặc đồ dở dang, tôi cuống lên tìm {vi} khắp nơi cho tới khi nhận ra nãy giờ tìm nhầm chỗ."],
        ],
        food: [
          ["Als Trost schnappte ich mir schnell {akk_indef}, fiel dabei aber fast über meine eigenen Schuhe.", "Để tự an ủi, tôi vội chộp lấy {vi} nhưng suýt nữa thì vấp ngã vào chính đôi giày của mình."],
          ["Immerhin schmeckte {nom} so gut, dass mein Ärger sofort halb verflogen war.", "Ít ra thì {vi} ngon đến mức cơn bực của tôi bay biến mất một nửa ngay lập tức."],
        ],
        place: [
          ["Kurz darauf stand ich völlig außer Atem vor {dat} und stellte fest, dass ich fünf Minuten zu früh war.", "Ngay sau đó tôi đứng thở hổn hển trước {vi} rồi phát hiện ra mình còn đến sớm tận năm phút."],
          ["Statt direkt abzubiegen, landete ich aus Versehen genau bei {dat}.", "Thay vì rẽ thẳng, tôi lại vô tình đi lạc đúng tới {vi}."],
        ],
        nature_animal: [
          ["Als ob das nicht reichte, beobachtete mich plötzlich {nom_indef} ganz neugierig vom Wegesrand.", "Như thể chừng đó chưa đủ, bỗng có {vi} từ bên vệ đường nhìn tôi đầy tò mò."],
          ["Wenig später sorgte auch noch {nom_indef} für ein kleines Grinsen bei allen Passanten.", "Một lát sau, thêm cả {vi} lại khiến mấy người đi đường bật cười theo."],
        ],
        person: [
          ["Zum Glück sah {nom_indef} die ganze Szene und lachte so herzlich mit, dass mir nichts mehr peinlich war.", "May thay {vi} chứng kiến cả cảnh đó và cười sảng khoái cùng tôi khiến tôi hết sạch ngại ngùng."],
          ["Selbst {nom} konnte sich ein Schmunzeln nicht verkneifen und winkte mir fröhlich zu.", "Đến cả {vi} cũng không nhịn được cười và vẫy tay chào tôi thật vui vẻ."],
        ],
        feeling_abstract: [
          ["Mitten in diesem kleinen Chaos spürte ich plötzlich eine unerwartete Welle von {word}.", "Giữa khung cảnh hơi lộn xộn ấy, tôi bỗng cảm nhận được một làn sóng {vi} thật bất ngờ."],
          ["Am Ende verwandelte sich die ganze Aufregung doch noch in {akk}.", "Cuối cùng thì mọi sự cuống cuồng cũng hóa thành {vi} trọn vẹn."],
        ],
        generic_noun: [
          ["Und als ob es geplant gewesen wäre, spielte auch {nom} noch eine witzige Nebenrolle.", "Và như thể được sắp đặt từ trước, ngay cả {vi} cũng đóng một vai phụ hài hước."],
          ["Ohne {akk} wäre dieser Morgen nur halb so lustig gewesen.", "Không có {vi} thì buổi sáng nay chắc chỉ vui bằng một nửa."],
        ],
        action: [
          ["Eigentlich wollte ich ganz seriös {word}, aber mein Plan hatte offensichtlich Humor.", "Thật ra tôi định nghiêm túc {vi}, nhưng rõ ràng kế hoạch của tôi lại có khiếu hài hước."],
          ["Mir blieb nichts anderes übrig, als tief durchzuatmen und einfach weiter zu {word}.", "Tôi chẳng còn cách nào khác ngoài hít thở sâu và cứ thế tiếp tục {vi}."],
        ],
        adjective: [
          ["Die ganze Situation war im Nachhinein so herrlich {word_lower}, dass ich nicht böse sein konnte.", "Cả tình huống ấy nghĩ lại thật {vi} đến mức tôi chẳng thể giận nổi."],
          ["Selbst die Leute neben mir fanden den Moment ziemlich {word_lower}.", "Đến cả những người đứng cạnh tôi cũng thấy khoảnh khắc đó khá {vi}."],
        ],
        adverb: [
          ["Alles lief anders als gedacht, doch {word_lower} endete der Morgen besser als geplant.", "Mọi thứ diễn ra khác hẳn dự tính, nhưng {vi} buổi sáng lại kết thúc suôn sẻ hơn cả mong đợi."],
          ["{word_cap} nahm ich das kleine Missgeschick mit einem Lächeln hin.", "{vi_cap}, tôi đón nhận sự cố nho nhỏ đó bằng một nụ cười."],
        ],
      },
    },
  };

  function cleanViMeaning(meaningVi) {
    let text = String(meaningVi || "").replace(/\([^)]*\)/g, "").trim();
    for (const sep of [";", "/", ","]) {
      if (text.includes(sep)) {
        text = text.split(sep)[0].trim();
      }
    }
    text = text.replace(/\s+/g, " ").replace(/^[ .,:;]+|[ .,:;]+$/g, "");
    if (!text) return "từ này";
    return text[0].toLowerCase() + text.slice(1);
  }

  function declineNoun(article, word, kase = "nom", definite = true) {
    const art = String(article || "").trim().toLowerCase();
    if (art.includes("số nhiều") || art.includes("plural")) {
      return kase === "dat" ? `den ${word}` : `die ${word}`;
    }
    if (!["der", "die", "das"].includes(art)) return word;
    const defTable = {
      der: { nom: "der", akk: "den", dat: "dem", gen: "des" },
      die: { nom: "die", akk: "die", dat: "der", gen: "der" },
      das: { nom: "das", akk: "das", dat: "dem", gen: "des" },
    };
    const indefTable = {
      der: { nom: "ein", akk: "einen", dat: "einem", gen: "eines" },
      die: { nom: "eine", akk: "eine", dat: "einer", gen: "einer" },
      das: { nom: "ein", akk: "ein", dat: "einem", gen: "eines" },
    };
    const chosen = (definite ? defTable : indefTable)[art][kase] || art;
    return `${chosen} ${word}`;
  }

  function classifyStoryWord(w) {
    const pos = String(w.part_of_speech || "").toLowerCase();
    const wordLower = String(w.word || "").toLowerCase();
    const tagsText = (w.tags || []).map((t) => String(t).toLowerCase()).join(" ");

    if (pos.includes("động từ")) return ["verb", "action"];
    if (pos.includes("liên từ") || (pos.includes("trạng từ") && !pos.includes("tính từ"))) return ["adv", "adverb"];
    if (pos.includes("tính từ")) return ["adj", "adjective"];

    for (const [cat, keywords] of Object.entries(STORY_CATEGORY_KEYWORDS)) {
      if (keywords.some((kw) => wordLower.includes(kw))) return ["noun", cat];
    }

    if (tagsText.includes("ẩm thực")) return ["noun", "food"];
    if (tagsText.includes("nơi chốn") || tagsText.includes("du lịch")) return ["noun", "place"];
    if (tagsText.includes("động vật") || tagsText.includes("thiên nhiên") || tagsText.includes("thời tiết")) return ["noun", "nature_animal"];
    if (tagsText.includes("đồ vật") || tagsText.includes("giao thông") || tagsText.includes("quần áo")) return ["noun", "object"];
    if (tagsText.includes("con người")) return ["noun", "person"];
    if (tagsText.includes("cảm xúc") || tagsText.includes("tư duy") || tagsText.includes("văn hóa")) return ["noun", "feeling_abstract"];
    if (tagsText.includes("thời gian") || tagsText.includes("lễ hội")) return ["noun", "time_event"];

    return ["noun", "generic_noun"];
  }

  function renderStoryBeat(w, topic, usedVariations) {
    const [, cat] = classifyStoryWord(w);
    const plot = COHERENT_STORY_PLOTS[topic] || COHERENT_STORY_PLOTS.alltag;
    const beatsForCat = plot.beats[cat] || plot.beats.generic_noun;
    const varIdx = usedVariations[cat] || 0;
    usedVariations[cat] = varIdx + 1;
    const [tplDe, tplVi] = beatsForCat[varIdx % beatsForCat.length];

    const word = String(w.word || "").trim();
    const article = String(w.article || "").trim();
    const viGloss = cleanViMeaning(w.meaning_vi);
    const viCap = viGloss ? viGloss[0].toUpperCase() + viGloss.slice(1) : viGloss;

    const tokens = {
      word,
      word_lower: word.toLowerCase(),
      word_cap: word ? word[0].toUpperCase() + word.slice(1) : word,
      nom: declineNoun(article, word, "nom", true),
      akk: declineNoun(article, word, "akk", true),
      dat: declineNoun(article, word, "dat", true),
      nom_indef: declineNoun(article, word, "nom", false),
      akk_indef: declineNoun(article, word, "akk", false),
      dat_indef: declineNoun(article, word, "dat", false),
    };

    const deSentence = tplDe.replace(/\{(\w+)\}/g, (_, k) => tokens[k] ?? "");
    const viSentence = tplVi.replace(/\{(\w+)\}/g, (_, k) => (k === "vi_cap" ? viCap : viGloss));
    return { de: deSentence, vi: viSentence };
  }

  let curatedCache = null;

  function nowIso() {
    return new Date().toISOString();
  }

  function readStorage(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function writeStorage(key, val) {
    localStorage.setItem(key, JSON.stringify(val));
  }

  async function loadCuratedDictionary() {
    if (curatedCache) return curatedCache;
    try {
      const resp = await fetch("./dictionary.json");
      if (resp.ok) {
        curatedCache = await resp.json();
        return curatedCache;
      }
    } catch (_) {}
    curatedCache = [];
    return curatedCache;
  }

  async function ensureSeeded() {
    const dict = await loadCuratedDictionary();
    const seeded = localStorage.getItem(KEYS.seeded);
    const words = readStorage(KEYS.words, []);
    if (!seeded && words.length === 0 && dict.length > 0) {
      let nextId = 1;
      const seededWords = [];
      for (const name of STARTER_WORDS) {
        const entry = dict.find((d) => d.word.toLowerCase() === name.toLowerCase());
        if (entry) {
          const ts = nowIso();
          seededWords.push({
            id: nextId++,
            word: entry.word,
            article: entry.article || "",
            plural: entry.plural || "",
            part_of_speech: entry.part_of_speech || "",
            ipa: entry.ipa || "",
            level: entry.level || "A1",
            meaning_vi: entry.meaning_vi,
            meaning_en: entry.meaning_en || "",
            breakdown: entry.breakdown || "",
            examples: entry.examples || [],
            mnemonic: entry.mnemonic || "",
            image_url: entry.image_url || "",
            images: entry.images || [],
            video_url: entry.video_url || "",
            native_audio_url: entry.native_audio_url || "",
            notes: "",
            mastery: 0,
            times_reviewed: 0,
            times_correct: 0,
            next_review_at: ts,
            created_at: ts,
            updated_at: ts,
          });
        }
      }
      writeStorage(KEYS.words, seededWords);
      localStorage.setItem(KEYS.seeded, "1");
    }
  }

  function stripArticle(rawQuery) {
    const cleaned = String(rawQuery || "").trim().replace(/\s+/g, " ");
    const m = cleaned.match(/^(der|die|das|ein|eine)\s+(.+)$/i);
    if (m) return [m[1].toLowerCase(), m[2].trim()];
    return ["", cleaned];
  }

  function normalizeUmlauts(text) {
    return String(text || "")
      .normalize("NFC")
      .trim()
      .toLowerCase()
      .replace(/ä/g, "ae")
      .replace(/ö/g, "oe")
      .replace(/ü/g, "ue")
      .replace(/ß/g, "ss");
  }

  function stripDiacriticsSimple(text) {
    return String(text || "")
      .normalize("NFC")
      .trim()
      .toLowerCase()
      .replace(/ä/g, "a")
      .replace(/ö/g, "o")
      .replace(/ü/g, "u")
      .replace(/ß/g, "ss");
  }

  function applyGermanTypoFixes(text) {
    return stripDiacriticsSimple(text)
      .replace(/lichweise$/, "licherweise")
      .replace(/lichkeite$/, "lichkeit")
      .replace(/schafft$/, "schaft")
      .replace(/unng$/, "ung");
  }

  function similarityRatio(a, b) {
    const s1 = String(a || "");
    const s2 = String(b || "");
    if (!s1 && !s2) return 1;
    if (!s1 || !s2) return 0;
    if (s1 === s2) return 1;
    const m = s1.length;
    const n = s2.length;
    const dp = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));
    for (let i = 0; i <= m; i += 1) dp[i][0] = i;
    for (let j = 0; j <= n; j += 1) dp[0][j] = j;
    for (let i = 1; i <= m; i += 1) {
      for (let j = 1; j <= n; j += 1) {
        const cost = s1[i - 1] === s2[j - 1] ? 0 : 1;
        dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
      }
    }
    return 1 - dp[m][n] / Math.max(m, n);
  }

  function findCuratedWord(dict, rawQuery) {
    const [, bare] = stripArticle(rawQuery);
    if (!bare) return null;
    const bareLower = bare.normalize("NFC").toLowerCase();
    const bareAscii = normalizeUmlauts(bare);
    for (const entry of dict) {
      if (entry.word.normalize("NFC").toLowerCase() === bareLower) return { ...entry };
    }
    for (const entry of dict) {
      if (normalizeUmlauts(entry.word) === bareAscii) return { ...entry };
    }
    return null;
  }

  function suggestCuratedWords(dict, rawQuery, maxResults = 5) {
    const [, bare] = stripArticle(rawQuery);
    if (!bare) return [];
    const qRaw = bare.normalize("NFC").toLowerCase();
    const qSimple = stripDiacriticsSimple(bare);
    const qTypo = applyGermanTypoFixes(bare);

    const scored = [];
    for (const entry of dict) {
      const w = entry.word;
      const wRaw = w.normalize("NFC").toLowerCase();
      const wSimple = stripDiacriticsSimple(w);
      const r1 = similarityRatio(qRaw, wRaw);
      const r2 = similarityRatio(qSimple, wSimple);
      const r3 = similarityRatio(qTypo, wSimple);
      const score = Math.max(r1, r2, r3 * 0.98);
      if (score >= 0.65) scored.push([w, Number(score.toFixed(4))]);
    }
    scored.sort((a, b) => b[1] - a[1]);
    return scored.slice(0, maxResults);
  }

  async function fetchJsonWithTimeout(url, options = {}, timeoutMs = 4000) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const resp = await fetch(url, { ...options, signal: controller.signal });
      if (!resp.ok) return null;
      return await resp.json();
    } catch (_) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function fetchMyMemory(text, targetLang, sourceLang = "de") {
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=${sourceLang}|${targetLang}`;
    const data = await fetchJsonWithTimeout(url);
    const translated = data?.responseData?.translatedText;
    if (translated && translated.trim().toLowerCase() !== text.trim().toLowerCase()) {
      return translated.trim();
    }
    return "";
  }

  async function checkLanguageToolDe(word) {
    const body = new URLSearchParams({ text: word, language: "de-DE" });
    const data = await fetchJsonWithTimeout(
      "https://api.languagetool.org/v2/check",
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json" },
        body,
      },
      4000
    );
    if (!data) return { available: false, is_error: false, replacements: [], capitalization_fix: "" };
    const matches = data.matches || [];
    for (const m of matches) {
      const ruleId = String(m.rule?.id || "").toUpperCase();
      const issueType = String(m.rule?.issueType || "").toLowerCase();
      if (
        ruleId.includes("MORFOLOGIK") ||
        ruleId.includes("SPELLER") ||
        ruleId.includes("TYPO") ||
        issueType === "misspelling"
      ) {
        const repls = (m.replacements || []).map((r) => String(r.value || "").trim()).filter(Boolean).slice(0, 5);
        const capMatch = repls.find((r) => r.toLowerCase() === word.trim().toLowerCase()) || "";
        if (capMatch) {
          return { available: true, is_error: false, replacements: repls, capitalization_fix: capMatch };
        }
        return { available: true, is_error: true, replacements: repls, capitalization_fix: "" };
      }
    }
    return { available: true, is_error: false, replacements: [], capitalization_fix: "" };
  }

  function cleanWikitextSentence(raw) {
    return raw
      .replace(/<ref[^>]*>[\s\S]*?<\/ref>/g, "")
      .replace(/<ref[^/]*\/>/g, "")
      .replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1")
      .replace(/\[\[([^\]]+)\]\]/g, "$1")
      .replace(/\{\{[^}]*\}\}/g, "")
      .replace(/'''|''/g, "")
      .replace(/\s+/g, " ")
      .trim();
  }

  function parseDeWiktionaryWikitext(title, wikitext) {
    const result = {
      exists_de: false,
      canonical_title: title,
      ipa: "",
      article: "",
      plural: "",
      part_of_speech: "",
      meaning_vi: "",
      meaning_en: "",
      examples: [],
    };
    if (!wikitext || !wikitext.includes("{{Sprache|Deutsch}}")) return result;
    const startIdx = wikitext.indexOf("{{Sprache|Deutsch}}");
    let section = wikitext.slice(startIdx);
    const nextLang = section.match(/\n==\s*[^=\n]+\(\{\{Sprache\|(?!Deutsch)[^}]+\}\}\)\s*==/);
    if (nextLang) section = section.slice(0, nextLang.index);
    result.exists_de = true;

    const posMap = {
      Substantiv: "Danh từ",
      Verb: "Động từ",
      Adjektiv: "Tính từ",
      Adverb: "Trạng từ",
      Konjunktion: "Liên từ",
      Präposition: "Giới từ",
      Pronomen: "Đại từ",
      Numerale: "Số từ",
      Interjektion: "Thán từ",
    };

    const wartMatch = section.match(/===\s*\{\{Wortart\|([^|}]+)\|Deutsch\}\}([^\n=]*)/);
    if (wartMatch) {
      const rawPos = wartMatch[1].trim();
      const tail = wartMatch[2] || "";
      result.part_of_speech = posMap[rawPos] || rawPos;
      if (tail.includes("{{m}}")) result.article = "der";
      else if (tail.includes("{{f}}")) result.article = "die";
      else if (tail.includes("{{n}}")) result.article = "das";
    }
    if (!result.article) {
      const gm = section.match(/\|Genus(?:\s*1)?\s*=\s*([mfn])\b/);
      if (gm) result.article = { m: "der", f: "die", n: "das" }[gm[1]] || "";
    }
    const pm = section.match(/\|Nominativ Plural(?:\s*1)?\s*=\s*([^\n|]+)/);
    if (pm) {
      const plRaw = pm[1].trim();
      if (plRaw && !["—", "-", "kein Plural"].includes(plRaw)) {
        result.plural = plRaw.toLowerCase().startsWith("die ") ? plRaw : `die ${plRaw}`;
      }
    }
    const ipaM = section.match(/\{\{Lautschrift\|([^}|]+)/);
    if (ipaM) result.ipa = `/${ipaM[1].trim()}/`;

    const viMatches = Array.from(section.matchAll(/\{\{Ü\|vi\|([^}|]+)/g)).map((m) => m[1].trim()).filter(Boolean);
    if (viMatches.length) result.meaning_vi = Array.from(new Set(viMatches)).slice(0, 3).join(", ");

    const enMatches = Array.from(section.matchAll(/\{\{Ü\|en\|([^}|]+)/g)).map((m) => m[1].trim()).filter(Boolean);
    if (enMatches.length) result.meaning_en = Array.from(new Set(enMatches)).slice(0, 3).join(", ");

    const exMatch = section.match(/\{\{Beispiele\}\}\s*\n([\s\S]*?)(?:\n\{\{|$)/);
    if (exMatch) {
      for (const line of exMatch[1].split("\n")) {
        const tr = line.trim();
        if (!tr.startsWith(":") || tr.includes("Beispiele fehlen")) continue;
        const cleaned = cleanWikitextSentence(tr.replace(/^:\[\d+[a-z]?\]\s*/, ""));
        if (cleaned.length >= 8 && cleaned.length <= 180) {
          result.examples.push(cleaned);
          if (result.examples.length >= 2) break;
        }
      }
    }
    return result;
  }

  async function fetchWiktionaryEntry(word) {
    const info = {
      available: false,
      exists_de: false,
      canonical_title: "",
      ipa: "",
      article: "",
      plural: "",
      part_of_speech: "",
      meaning_vi: "",
      meaning_en: "",
      examples: [],
    };
    const candidates = [word];
    if (word && word[0] === word[0].toLowerCase()) candidates.push(word[0].toUpperCase() + word.slice(1));
    else if (word && word[0] === word[0].toUpperCase()) candidates.push(word.toLowerCase());
    const titlesParam = Array.from(new Set(candidates)).join("|");
    const url = `https://de.wiktionary.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&redirects=1&titles=${encodeURIComponent(titlesParam)}&format=json&origin=*`;
    const data = await fetchJsonWithTimeout(url);
    if (!data) return info;
    info.available = true;
    const pages = data.query?.pages || {};
    for (const [pid, page] of Object.entries(pages)) {
      if (String(pid) === "-1") continue;
      const rev = page.revisions?.[0];
      const wikitext = rev?.slots?.main?.["*"] || rev?.["*"] || "";
      const parsed = parseDeWiktionaryWikitext(page.title || word, wikitext);
      if (parsed.exists_de) return { available: true, ...parsed };
    }
    return info;
  }

  async function fetchWiktionarySuggestions(word) {
    const url = `https://de.wiktionary.org/w/api.php?action=query&list=search&srsearch=${encodeURIComponent(word)}&srinfo=suggestion&srlimit=5&format=json&origin=*`;
    const data = await fetchJsonWithTimeout(url);
    if (!data) return [];
    const sugs = [];
    const s = data.query?.searchinfo?.suggestion;
    if (s && !s.includes(" ")) sugs.push(s.trim());
    for (const item of data.query?.search || []) {
      const t = String(item.title || "").trim();
      if (t && !t.includes(" ") && !t.includes(":") && !sugs.includes(t)) sugs.push(t);
    }
    return sugs.slice(0, 5);
  }

  function isValidOfflineCompound(word) {
    const w = word.trim().toLowerCase();
    if (!w || !/^[a-zäöüß-]+$/.test(w)) return false;
    if (COMPOUND_ROOTS[w]) return true;
    const roots = Object.keys(COMPOUND_ROOTS).sort((a, b) => b.length - a.length);
    const prefixes = [...Object.keys(SEPARABLE_PREFIXES), ...Object.keys(INSEPARABLE_PREFIXES)].sort((a, b) => b.length - a.length);
    const suffixes = ["ungen", "ung", "heiten", "heit", "keiten", "keit", "schaften", "schaft", "chen", "lein", "ling"];
    const linkers = ["", "s", "es", "n", "en"];
    const memo = {};

    function canParse(pos, parts) {
      if (pos === w.length) return parts >= 2 || (parts === 1 && Boolean(COMPOUND_ROOTS[w]));
      if (pos in memo) return memo[pos];
      if (pos === 0) {
        for (const pref of prefixes) {
          if (w.startsWith(pref) && canParse(pref.length, parts + 1)) {
            memo[pos] = true;
            return true;
          }
        }
      }
      for (const root of roots) {
        if (w.startsWith(root, pos)) {
          const endPos = pos + root.length;
          for (const lnk of linkers) {
            if (lnk && !w.startsWith(lnk, endPos)) continue;
            if (canParse(endPos + lnk.length, parts + 1)) {
              memo[pos] = true;
              return true;
            }
          }
        }
      }
      if (parts >= 1) {
        for (const suf of suffixes) {
          if (w.startsWith(suf, pos) && pos + suf.length === w.length) {
            memo[pos] = true;
            return true;
          }
        }
      }
      memo[pos] = false;
      return false;
    }

    return canParse(0, 0);
  }

  function analyzeMorphology(word, userArticle = "") {
    const wClean = word.trim();
    const wLower = wClean.toLowerCase();
    const isCap = Boolean(wClean) && wClean[0] === wClean[0].toUpperCase() && wClean[0] !== wClean[0].toLowerCase();

    let detectedArticle = ["der", "die", "das"].includes(userArticle) ? userArticle : "";
    let genderReason = "";
    let pos = "Từ vựng";
    const breakdownParts = [];
    const tips = [];

    for (const rule of GENDER_SUFFIX_RULES) {
      const hit = rule.suffixes.find((s) => wLower.endsWith(s) && wLower.length > s.length + 2);
      if (hit) {
        if (!detectedArticle) detectedArticle = rule.article;
        genderReason = `Đuôi '-${hit}': ${rule.reason}`;
        pos = "Danh từ";
        break;
      }
    }

    const matched = [];
    for (const [root, [meaning, rootArt]] of Object.entries(COMPOUND_ROOTS)) {
      const idx = wLower.indexOf(root);
      if (idx !== -1 && root.length >= 3 && wLower !== root) {
        matched.push([idx, root, meaning, rootArt]);
      }
    }
    matched.sort((a, b) => a[0] - b[0] || b[1].length - a[1].length);
    const chosen = [];
    let lastEnd = -1;
    for (const item of matched) {
      if (item[0] >= lastEnd) {
        chosen.push(item);
        lastEnd = item[0] + item[1].length;
      }
    }
    if (chosen.length) {
      for (const [, root, meaning] of chosen) breakdownParts.push(`${root} (${meaning})`);
      const [, lastRoot, lastMeaning, lastArt] = chosen[chosen.length - 1];
      if (wLower.endsWith(lastRoot) && lastArt) {
        pos = "Danh từ";
        if (!detectedArticle) detectedArticle = lastArt;
        tips.push(`Từ ghép có thành phần cuối '${lastRoot}' (${lastMeaning}) nên mang giống '${lastArt} ${wClean}'.`);
      }
    }

    if (!isCap && (wLower.endsWith("en") || wLower.endsWith("ern") || wLower.endsWith("eln"))) {
      pos = "Động từ";
      detectedArticle = "";
      const sepKey = Object.keys(SEPARABLE_PREFIXES).sort((a, b) => b.length - a.length).find((p) => wLower.startsWith(p) && wLower.length > p.length + 3);
      if (sepKey) {
        pos = "Động từ (tách)";
        breakdownParts.push(`${sepKey}- (${SEPARABLE_PREFIXES[sepKey]}) + ${wClean.slice(sepKey.length)}`);
        tips.push(`Tiền tố tách '${sepKey}-': ở thì hiện tại sẽ tách ra cuối câu.`);
      } else {
        const insepKey = Object.keys(INSEPARABLE_PREFIXES).sort((a, b) => b.length - a.length).find((p) => wLower.startsWith(p) && wLower.length > p.length + 3);
        if (insepKey) {
          pos = "Động từ (không tách)";
          breakdownParts.push(`${insepKey}- (${INSEPARABLE_PREFIXES[insepKey]}) + ${wClean.slice(insepKey.length)}`);
          tips.push(`Tiền tố không tách '${insepKey}-': luôn dính liền và quá khứ phân từ không thêm 'ge-'.`);
        }
      }
    }

    if (isCap && pos === "Từ vựng") pos = "Danh từ";
    if (genderReason) tips.push(genderReason);

    const phonetic = [];
    if (wLower.includes("sch")) phonetic.push("'sch' đọc như 'sh'");
    if (wLower.includes("ei")) phonetic.push("'ei' đọc là 'ai'");
    if (wLower.includes("ie")) phonetic.push("'ie' đọc là 'i' kéo dài");
    if (wLower.includes("eu") || wLower.includes("äu")) phonetic.push("'eu/äu' đọc là 'oi'");
    if (/[äöü]/.test(wLower)) phonetic.push("chú ý phát âm tròn môi ở nguyên âm umlaut (ä/ö/ü)");
    if (phonetic.length) tips.push(`Mẹo phát âm: ${phonetic.join("; ")}.`);

    const breakdown = breakdownParts.length
      ? breakdownParts.join(" + ")
      : pos === "Danh từ"
      ? "Danh từ viết hoa chữ cái đầu theo quy tắc tiếng Đức."
      : "Ghi nhớ từ này cùng cụm câu ngắn để phản xạ nhanh.";

    if (!tips.length) {
      tips.push(`Hãy gắn từ '${wClean}' với một hình ảnh cụ thể trong đầu và đọc to 3 lần cùng câu ví dụ.`);
    }

    return { article: detectedArticle, part_of_speech: pos, breakdown, mnemonic: tips.join(" ") };
  }

  function buildFallbackExamples(word, article, meaningVi, pos) {
    if (pos.includes("Động từ")) {
      return [
        { de: `Ich möchte heute dieses Wort '${word}' im Gespräch benutzen.`, vi: `Hôm nay tôi muốn dùng từ '${word}' (${meaningVi}) trong hội thoại.` },
        { de: `Wir können das jeden Tag zusammen ${word}.`, vi: `Chúng ta có thể cùng nhau '${meaningVi}' (${word}) mỗi ngày.` },
      ];
    }
    if (pos.includes("Tính từ")) {
      return [
        { de: `Das finde ich heute wirklich sehr ${word.toLowerCase()}.`, vi: `Hôm nay tôi thấy điều đó thật sự rất ${meaningVi}.` },
        { de: `Ein ${word.toLowerCase()}er Moment macht den Tag viel schöner.`, vi: `Một khoảnh khắc ${meaningVi} khiến cả ngày trở nên tươi đẹp hơn.` },
      ];
    }
    const cap = word ? word[0].toUpperCase() + word.slice(1) : word;
    const phrase = article ? `${article} ${cap}` : cap;
    return [
      { de: `Auf Deutsch sagt man '${phrase}', wenn man über ${meaningVi} spricht.`, vi: `Trong tiếng Đức người ta nói '${phrase}' khi nhắc đến ${meaningVi}.` },
      { de: `Ich merke mir '${phrase}' mit einem klaren Bild im Kopf.`, vi: `Tôi ghi nhớ từ '${phrase}' (${meaningVi}) bằng một hình ảnh rõ ràng trong đầu.` },
    ];
  }

  async function fetchMedia(word, imageQuery = "") {
    const [, bare] = stripArticle(word);
    const searchTerm = (imageQuery || bare).trim();
    const images = [];
    const videos = [];
    let nativeAudioUrl = "";

    for (const [lang, term] of [["en", searchTerm], ["de", bare]]) {
      if (images.length >= 4 || !term) continue;
      const wikiUrl = `https://${lang}.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(term.replace(/ /g, "_"))}`;
      const data = await fetchJsonWithTimeout(wikiUrl, {}, 3000);
      const thumb = data?.thumbnail?.source;
      if (thumb && !images.includes(thumb) && !thumb.toLowerCase().endsWith(".svg")) {
        images.push(thumb);
      }
    }

    if (images.length < 4 && searchTerm) {
      const cUrl = `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrlimit=8&gsrsearch=${encodeURIComponent(searchTerm)}&prop=imageinfo&iiprop=url|mime&iiurlwidth=640&format=json&origin=*`;
      const cdata = await fetchJsonWithTimeout(cUrl, {}, 3500);
      const pages = cdata?.query?.pages || {};
      for (const page of Object.values(pages)) {
        const info = page.imageinfo?.[0];
        if (!info) continue;
        const url = info.thumburl || info.url || "";
        const titleLower = String(page.title || "").toLowerCase();
        if (
          ["image/jpeg", "image/png", "image/webp"].includes(info.mime) &&
          url &&
          !titleLower.includes("flag") &&
          !titleLower.includes("map") &&
          !titleLower.includes("icon") &&
          !images.includes(url)
        ) {
          images.push(url);
          if (images.length >= 4) break;
        }
      }
    }

    if (bare) {
      const cands = [bare, bare[0].toUpperCase() + bare.slice(1), bare.toLowerCase()];
      for (const cand of Array.from(new Set(cands))) {
        const aUrl = `https://commons.wikimedia.org/w/api.php?action=query&titles=${encodeURIComponent("File:De-" + cand + ".ogg")}&prop=imageinfo&iiprop=url&format=json&origin=*`;
        const adata = await fetchJsonWithTimeout(aUrl, {}, 3000);
        const pages = adata?.query?.pages || {};
        for (const [pid, page] of Object.entries(pages)) {
          if (pid !== "-1" && page.imageinfo?.[0]?.url) {
            nativeAudioUrl = page.imageinfo[0].url;
            break;
          }
        }
        if (nativeAudioUrl) break;
      }
    }

    const encodedBare = encodeURIComponent(bare);
    return {
      images: images.slice(0, 4),
      native_audio_url: nativeAudioUrl,
      commons_videos: videos,
      youglish_url: `https://youglish.com/pronounce/${encodedBare}/german`,
      youtube_search_url: `https://www.youtube.com/results?search_query=Deutsch+${encodedBare}+Beispiel+Aussprache`,
      dw_url: `https://learngerman.dw.com/de/search?search=${encodedBare}`,
    };
  }

  async function geminiGenerate(prompt, apiKey) {
    if (!apiKey) return null;
    const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${encodeURIComponent(apiKey)}`;
    const data = await fetchJsonWithTimeout(
      url,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contents: [{ parts: [{ text: prompt }] }],
          generationConfig: { temperature: 0.6, responseMimeType: "application/json" },
        }),
      },
      12000
    );
    const text = data?.candidates?.[0]?.content?.parts?.[0]?.text;
    if (!text) return null;
    try {
      const cleaned = text.trim().replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/, "");
      return JSON.parse(cleaned);
    } catch (_) {
      return null;
    }
  }

  async function resolveValidNonGemini(dict, bare, userArt) {
    const curated = findCuratedWord(dict, userArt ? `${userArt} ${bare}` : bare);
    if (curated) {
      const media = await fetchMedia(curated.word, curated.image_query || "");
      return {
        ...curated,
        source: "curated",
        was_corrected: false,
        original_query: bare,
        suggestions: [],
        ...media,
      };
    }

    const wiki = await fetchWiktionaryEntry(bare);
    const ltRes = await checkLanguageToolDe(bare);
    const isVerifiedOnline = Boolean(wiki.exists_de || (ltRes.available && !ltRes.is_error));
    const allOffline = !wiki.available && !ltRes.available;
    const topCurated = allOffline ? suggestCuratedWords(dict, bare, 1) : [];
    const likelyTypoOffline = Boolean(topCurated.length && topCurated[0][1] >= 0.85 && !COMPOUND_ROOTS[bare.toLowerCase()]);

    if (isVerifiedOnline || (allOffline && !likelyTypoOffline && isValidOfflineCompound(bare))) {
      if (ltRes.capitalization_fix && !wiki.canonical_title) wiki.canonical_title = ltRes.capitalization_fix;
      const lookupTerm = wiki.canonical_title || bare;
      let meaningEn = wiki.meaning_en || (await fetchMyMemory(lookupTerm, "en"));
      let meaningVi = wiki.meaning_vi || (await fetchMyMemory(lookupTerm, "vi"));
      if (!meaningVi && wiki.article) meaningVi = await fetchMyMemory(`${wiki.article} ${lookupTerm}`, "vi");
      if (!meaningVi && meaningEn) meaningVi = await fetchMyMemory(meaningEn, "vi", "en");

      if (isVerifiedOnline && !wiki.exists_de && !meaningVi && !meaningEn) return null;

      const morph = analyzeMorphology(bare, wiki.article || userArt);
      let pos = wiki.part_of_speech || morph.part_of_speech;
      let article = wiki.article || (pos !== "Danh từ" ? "" : morph.article);
      const lowerBare = bare.toLowerCase();
      if (COMPOUND_ROOTS[lowerBare]) {
        const [rVi, rArt] = COMPOUND_ROOTS[lowerBare];
        if (!meaningVi) meaningVi = rVi;
        if (rArt && !article) article = rArt;
        if (rArt && pos === "Từ vựng") pos = "Danh từ";
      } else if (!meaningVi && meaningEn) {
        meaningVi = meaningEn;
      } else if (!meaningVi) {
        meaningVi = morph.breakdown;
      }

      if (["der", "die", "das"].includes(article) && pos === "Từ vựng") pos = "Danh từ";
      const canonicalWord = wiki.canonical_title || (pos === "Danh từ" && bare ? bare[0].toUpperCase() + bare.slice(1) : bare);

      const examples = [];
      for (const exDe of (wiki.examples || []).slice(0, 2)) {
        const exVi = await fetchMyMemory(exDe, "vi");
        examples.push({ de: exDe, vi: exVi || `Ví dụ sử dụng '${canonicalWord}'.` });
      }
      const finalExamples = examples.length ? examples : buildFallbackExamples(canonicalWord, article, meaningVi, pos);
      const imgQ = meaningEn || canonicalWord;
      const media = await fetchMedia(canonicalWord, imgQ);

      return {
        word: canonicalWord,
        article,
        plural: wiki.plural || "",
        part_of_speech: pos,
        ipa: wiki.ipa || "",
        level: "A2",
        meaning_vi: meaningVi,
        meaning_en: meaningEn,
        breakdown: morph.breakdown,
        examples: finalExamples,
        mnemonic: morph.mnemonic,
        image_query: imgQ,
        source: "smart_analyzer",
        was_corrected: false,
        original_query: bare,
        suggestions: [],
        ...media,
      };
    }
    return null;
  }

  async function findBestCorrection(dict, bare, ltRes, wikiSugs) {
    const candidates = [];
    for (const r of ltRes.replacements || []) {
      if (r && !r.includes(" ") && r.toLowerCase() !== bare.toLowerCase()) candidates.push(r);
    }
    for (const [w] of suggestCuratedWords(dict, bare, 5)) {
      if (w.toLowerCase() !== bare.toLowerCase()) candidates.push(w);
    }
    for (const ws of wikiSugs || []) {
      if (ws && !ws.includes(" ") && ws.toLowerCase() !== bare.toLowerCase()) candidates.push(ws);
    }
    if (/lichweise$/i.test(bare)) {
      const fixed = bare.replace(/lichweise$/i, "licherweise");
      const forms = [fixed];
      for (const [plain, uml] of [["a", "ä"], ["o", "ö"], ["u", "ü"]]) {
        const idx = fixed.toLowerCase().indexOf(plain);
        if (idx !== -1) forms.push(fixed.slice(0, idx) + uml + fixed.slice(idx + 1));
      }
      for (const hf of forms) {
        const cur = findCuratedWord(dict, hf);
        if (cur) candidates.push(cur.word);
      }
    }

    const seen = new Set();
    const unique = [];
    for (const c of candidates) {
      const cl = c.trim();
      if (cl && !seen.has(cl.toLowerCase()) && cl.toLowerCase() !== bare.toLowerCase()) {
        seen.add(cl.toLowerCase());
        unique.push(cl);
      }
    }

    const qSimple = stripDiacriticsSimple(bare);
    const qTypo = applyGermanTypoFixes(bare);
    const ranked = [];
    for (const c of unique) {
      const cSimple = stripDiacriticsSimple(c);
      const baseSim = Math.max(
        similarityRatio(bare.toLowerCase(), c.toLowerCase()),
        similarityRatio(qSimple, cSimple),
        similarityRatio(qTypo, cSimple) * 0.99
      );
      if (baseSim >= 0.62) {
        const curatedBonus = findCuratedWord(dict, c) ? 0.08 : 0;
        ranked.push([c, baseSim + curatedBonus]);
      }
    }
    ranked.sort((a, b) => b[1] - a[1]);
    if (!ranked.length) return [null, []];
    return [ranked[0][0], ranked.slice(1, 5).map((x) => x[0])];
  }

  function findSavedWord(wordText, article = "") {
    const words = readStorage(KEYS.words, []);
    const wl = String(wordText || "").trim().toLowerCase();
    const al = String(article || "").trim().toLowerCase();
    return (
      words.find((w) => w.word.toLowerCase() === wl && String(w.article || "").toLowerCase() === al) ||
      words.find((w) => w.word.toLowerCase() === wl) ||
      null
    );
  }

  function getStats() {
    const words = readStorage(KEYS.words, []);
    const quizzes = readStorage(KEYS.quizzes, []);
    const stories = readStorage(KEYS.stories, []);
    const totalQ = quizzes.reduce((s, q) => s + Number(q.total_questions || 0), 0);
    const totalOk = quizzes.reduce((s, q) => s + Number(q.correct_answers || 0), 0);
    return {
      total_words: words.length,
      mastered_words: words.filter((w) => Number(w.mastery || 0) >= 4).length,
      need_review: words.filter((w) => Number(w.mastery || 0) < 3).length,
      quiz_sessions: quizzes.length,
      avg_accuracy: totalQ ? Math.round((totalOk / totalQ) * 100) : 0,
      total_stories: stories.length,
    };
  }

  function getSettings(includeSecret = false) {
    const raw = readStorage(KEYS.settings, {
      gemini_api_key: "",
      tts_speed: 0.95,
      tts_voice: "",
      quiz_level: "B1-B2",
      b2c1_unlocked: false,
    });
    const key = raw.gemini_api_key || "";
    const masked = key ? (key.length > 8 ? `${key.slice(0, 4)}••••${key.slice(-4)}` : "••••") : "";
    const out = {
      has_gemini_key: Boolean(key),
      gemini_api_key_masked: masked,
      tts_speed: Number(raw.tts_speed || 0.95),
      tts_voice: raw.tts_voice || "",
      quiz_level: ["B1-B2", "B2-C1"].includes(raw.quiz_level) ? raw.quiz_level : "B1-B2",
      b2c1_unlocked: Boolean(raw.b2c1_unlocked),
    };
    if (includeSecret) out.gemini_api_key = key;
    return out;
  }

  async function handleLookup(query) {
    const [userArt, bare] = stripArticle(query);
    if (!bare || !/[A-Za-zÄÖÜäöüß]/.test(bare)) {
      throw new Error("Vui lòng nhập từ tiếng Đức hợp lệ cần tra.");
    }
    const dict = await loadCuratedDictionary();
    const settings = getSettings(true);

    if (settings.gemini_api_key) {
      const prompt = `Bạn là giáo viên tiếng Đức nghiêm túc và thân thiện dạy cho người Việt Nam.
Hãy kiểm tra từ người dùng nhập: "${query}".
QUY TẮC BẮT BUỘC:
1. Kiểm tra xem từ này có phải từ tiếng Đức có thật và đúng chính tả không.
2. Nếu từ viết SAI chính tả, hãy tự động sửa thành từ ĐÚNG và đặt "was_corrected": true, "original_query": "${bare}", "is_valid": true.
3. Nếu chuỗi nhập vào là vô nghĩa hoặc KHÔNG tồn tại trong tiếng Đức, trả về "is_valid": false và danh sách "suggestions" nếu có.
Trả về ĐÚNG 1 JSON object hợp lệ:
{
  "is_valid": true,
  "was_corrected": false,
  "original_query": "${bare}",
  "suggestions": [],
  "word": "từ chuẩn",
  "article": "der | die | das | ",
  "plural": "số nhiều hoặc chia thì",
  "part_of_speech": "Danh từ | Động từ | Tính từ | Trạng từ",
  "ipa": "/IPA/",
  "level": "A1 | A2 | B1",
  "meaning_vi": "nghĩa tiếng Việt",
  "meaning_en": "English meaning",
  "breakdown": "cấu tạo từ",
  "examples": [{"de": "...", "vi": "..."}],
  "mnemonic": "mẹo dễ nhớ",
  "image_query": "2-3 English keywords"
}`;
      const ai = await geminiGenerate(prompt, settings.gemini_api_key);
      if (ai) {
        if (ai.is_valid === false) {
          return {
            not_found: true,
            original_query: bare,
            message: `Từ '${bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.`,
            suggestions: (ai.suggestions || []).slice(0, 5),
          };
        }
        if (ai.word && ai.meaning_vi) {
          const media = await fetchMedia(ai.word, ai.image_query || "");
          const saved = findSavedWord(ai.word, ai.article || "");
          return {
            not_found: false,
            result: {
              ...ai,
              source: "gemini",
              was_corrected: Boolean(ai.was_corrected) && ai.word.toLowerCase() !== bare.toLowerCase(),
              original_query: bare,
              saved_id: saved ? saved.id : null,
              ...media,
            },
          };
        }
      }
    }

    const resolved = await resolveValidNonGemini(dict, bare, userArt);
    if (resolved) {
      const saved = findSavedWord(resolved.word, resolved.article || "");
      resolved.saved_id = saved ? saved.id : null;
      return { not_found: false, result: resolved };
    }

    const ltRes = await checkLanguageToolDe(bare);
    const wikiSugs = await fetchWiktionarySuggestions(bare);
    const [best, others] = await findBestCorrection(dict, bare, ltRes, wikiSugs);
    if (best) {
      const corrected = await resolveValidNonGemini(dict, best, userArt);
      if (corrected) {
        corrected.was_corrected = true;
        corrected.original_query = bare;
        corrected.suggestions = others.slice(0, 4);
        const saved = findSavedWord(corrected.word, corrected.article || "");
        corrected.saved_id = saved ? saved.id : null;
        return { not_found: false, result: corrected };
      }
    }

    const allSugs = Array.from(new Set([...(best ? [best] : []), ...others, ...wikiSugs])).filter(Boolean);
    return {
      not_found: true,
      original_query: bare,
      message: `Từ '${bare}' không có trong từ điển tiếng Đức hoặc viết sai chính tả.`,
      suggestions: allSugs.slice(0, 5),
    };
  }

  function shuffle(arr) {
    const copy = [...arr];
    for (let i = copy.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  const QUIZ_DIALOGUE_BANK = {
    krankenhaus: {
      "B1-B2": {
        a: "Sag mal, wo muss ich gleich aussteigen, um zur Notaufnahme zu kommen?",
        b: "Direkt an der nächsten Haltestelle, das Krankenhaus liegt gleich rechts hinter der Ampel.",
        vi: "Này, lát nữa mình xuống trạm nào để vào phòng cấp cứu? / Ngay trạm tiếp theo đấy, bệnh viện nằm ngay bên phải sau đèn giao thông.",
        art_s: "Gegenüber von _____ Krankenhaus befindet sich übrigens auch die Apotheke.",
        art_ans: "dem",
        art_note: "'gegenüber von' đi với Dativ; 'das Krankenhaus' chia Dativ thành 'dem Krankenhaus'.",
      },
      "B2-C1": {
        a: "Hat sich dein Kollege nach der Operation eigentlich schon wieder gemeldet?",
        b: "Ja, zum Glück! Er darf das Krankenhaus voraussichtlich schon übermorgen wieder verlassen.",
        vi: "Đồng nghiệp của bạn sau ca mổ đã liên lạc lại chưa? / Rồi, may quá! Dự kiến ngày kia anh ấy đã được xuất viện rồi.",
        art_s: "Ohne _____ Krankenhaus in unserer Nähe hätten wir heute ein echtes Problem gehabt.",
        art_ans: "das",
        art_note: "'ohne' luôn đi với Akkusativ; 'das Krankenhaus' giữ nguyên 'das'.",
      },
    },
    schmetterling: {
      "B1-B2": {
        a: "Schau mal dort drüben auf dem Balkon, was flattert denn da zwischen den Kräutern?",
        b: "Ach, wie schön! Das ist ein riesiger Schmetterling, der wohl Nektar sucht.",
        vi: "Nhìn kia ngoài ban công xem, cái gì đang bay rập rờn giữa đám rau thơm thế? / Ôi đẹp quá! Đó là một con bướm to đang tìm mật hoa đấy.",
        art_s: "Hast du _____ Schmetterling auf meinem Rucksack überhaupt bemerkt?",
        art_ans: "den",
        art_note: "'bemerken' lấy tân ngữ Akkusativ; 'der Schmetterling' chuyển thành 'den Schmetterling'.",
      },
      "B2-C1": {
        a: "Warum bleibst du mitten auf dem Weg stehen und zückst dein Handy?",
        b: "Warte kurz, sonst verscheuche ich diesen seltenen Schmetterling auf dem Lavendel noch.",
        vi: "Sao tự dưng bạn dừng giữa đường rút điện thoại ra thế? / Đợi xíu kẻo mình làm chú bướm quý trên khóm oải hương kia bay mất.",
        art_s: "Seit wann interessierst du dich eigentlich für _____ Schmetterling da im Garten?",
        art_ans: "den",
        art_note: "Cụm 'sich interessieren für' luôn đi với Akkusativ, nên dùng 'den Schmetterling'.",
      },
    },
    handschuh: {
      "B1-B2": {
        a: "Mir frieren auf dem Fahrrad langsam die Finger ein, hast du noch Ersatz dabei?",
        b: "Klar, in meiner Manteltasche müsste noch mindestens ein warmer Handschuh stecken.",
        vi: "Đạp xe nãy giờ tay mình cóng cả rồi, bạn còn mang cái nào dự phòng không? / Có chứ, trong túi áo khoác mình chắc vẫn còn ít nhất một chiếc găng tay ấm.",
        art_s: "Kannst du mir bitte _____ Handschuh dort auf der Bank kurz rüberreichen?",
        art_ans: "den",
        art_note: "'rüberreichen' đi với Akkusativ; 'der Handschuh' chia thành 'den Handschuh'.",
      },
      "B2-C1": {
        a: "Wieso suchst du denn jetzt noch unter dem Autositz herum? Wir sind eh schon spät dran.",
        b: "Ohne den zweiten Handschuh kann ich bei minus fünf Grad unmöglich losfahren.",
        vi: "Sao giờ bạn còn lục dưới gầm ghế ô tô thế, tụi mình trễ rồi đấy? / Thiếu chiếc găng tay còn lại thì trời âm năm độ mình không thể chạy xe được.",
        art_s: "Mit _____ Handschuh aus Wolle lassen sich die kalten Griffe deutlich besser aushalten.",
        art_ans: "dem",
        art_note: "'mit' luôn đi với Dativ; 'der Handschuh' chia thành 'dem Handschuh'.",
      },
    },
    gemütlichkeit: {
      "B1-B2": {
        a: "Warum gehst du im Herbst eigentlich so ungern in große Einkaufszentren?",
        b: "Mir fehlt dort einfach die entspannte Gemütlichkeit, die man in kleinen Läden sofort spürt.",
        vi: "Sao mùa thu bạn ngại vào các trung tâm thương mại lớn thế? / Ở đó thiếu hẳn sự ấm cúng thư thái mà mình cảm nhận ngay ở các tiệm nhỏ.",
        art_s: "Viele Gäste schätzen an diesem Viertel vor allem _____ Gemütlichkeit der alten Cafés.",
        art_ans: "die",
        art_note: "Mọi danh từ đuôi '-keit' là giống cái 'die', Akkusativ giữ nguyên 'die Gemütlichkeit'.",
      },
      "B2-C1": {
        a: "Was macht für dich persönlich eigentlich einen richtig gelungenen Sonntagabend aus?",
        b: "Gar nicht viel, Hauptsache eine ruhige Gemütlichkeit ohne Termine und ständige Nachrichten.",
        vi: "Với riêng bạn, điều gì làm nên một tối Chủ nhật trọn vẹn? / Chẳng cần gì nhiều, cốt yếu là sự thư thái ấm áp không lịch hẹn và không tin nhắn liên hồi.",
        art_s: "Nach dem stressigen Umzug sehnen wir uns alle nach _____ Gemütlichkeit unseres alten Wohnzimmers.",
        art_ans: "der",
        art_note: "'nach' đi với Dativ; 'die Gemütlichkeit' chuyển thành 'der Gemütlichkeit'.",
      },
    },
    fernweh: {
      "B1-B2": {
        a: "Du schaust dir schon seit zwanzig Minuten Flugverbindungen an, willst du wieder weg?",
        b: "Ertappt! Sobald die Tage grauer werden, packt mich sofort das Fernweh.",
        vi: "Bạn ngồi ngắm vé máy bay nãy giờ hai mươi phút rồi đấy, lại muốn đi đâu à? / Bị phát hiện rồi! Hễ trời xám xịt là cơn thèm đi xa lại trỗi dậy ngay.",
        art_s: "Gegen _____ Fernweh hilft bei mir meistens nur ein spontaner Wochenendtrip.",
        art_ans: "das",
        art_note: "'gegen' luôn đi với Akkusativ; 'das Fernweh' giữ nguyên 'das'.",
      },
      "B2-C1": {
        a: "Kaum bist du aus Lissabon zurück, planst du schon das nächste Ziel. Wirst du gar nicht müde?",
        b: "Im Gegenteil, mit jeder Reise wächst mein Fernweh eher noch ein Stück weiter.",
        vi: "Vừa từ Lisbon về bạn đã lên lịch điểm đến tiếp theo rồi, không thấy mệt à? / Ngược lại ấy chứ, sau mỗi chuyến đi nỗi khao khát phương xa của mình lại lớn thêm một chút.",
        art_s: "Trotz _____ Fernweh bleibe ich dieses Jahr erst einmal beruflich hier in Hamburg.",
        art_ans: "dem",
        art_note: "Trong hội thoại hiện đại, 'trotz' thường đi với Dativ nên dùng 'dem Fernweh'.",
      },
    },
    anfangen: {
      "B1-B2": {
        a: "Meinst du, wir schaffen die Präsentation heute noch rechtzeitig vor Feierabend?",
        b: "Wenn wir jetzt sofort damit anfangen, sind wir bis fünf Uhr locker durch.",
        vi: "Bạn nghĩ hôm nay tụi mình có làm kịp bài thuyết trình trước giờ tan làm không? / Nếu bắt tay vào làm ngay bây giờ thì năm giờ là xong thoải mái.",
      },
      "B2-C1": {
        a: "Hast du eigentlich eine Ahnung, womit wir bei diesem komplexen Bericht zuerst beginnen sollten?",
        b: "Am besten skizzieren wir zuerst nur die grobe Struktur, bevor wir mit den genauen Zahlen anfangen.",
        vi: "Bạn có ý tưởng nên bắt đầu báo cáo phức tạp này từ đâu trước không? / Tốt nhất mình phác thảo khung sườn trước khi bắt tay vào phần số liệu chi tiết.",
      },
    },
    fälschlicherweise: {
      "B1-B2": {
        a: "Warum stand auf meiner Rechnung denn plötzlich eine ganz andere Adresse?",
        b: "Tut mir leid, das System hat Ihre Daten fälschlicherweise mit denen eines anderen Kunden verwechselt.",
        vi: "Sao trên hóa đơn của tôi tự dưng lại ghi một địa chỉ khác hẳn thế? / Xin lỗi anh, hệ thống đã nhầm lẫn ghép sai dữ liệu của anh với một khách hàng khác.",
      },
      "B2-C1": {
        a: "Ich dachte, der Termin wurde schon letzte Woche komplett abgesagt?",
        b: "Das wurde im Rundschreiben fälschlicherweise so formuliert, tatsächlich findet das Treffen ganz regulär statt.",
        vi: "Tôi tưởng buổi hẹn tuần trước bị hủy hoàn toàn rồi chứ? / Trong thông báo chung đã diễn đạt sai lầm như vậy đấy, thực tế cuộc họp vẫn diễn ra bình thường.",
      },
    },
    frühstück: {
      "B1-B2": {
        a: "Sollen wir vor dem Meeting noch schnell einen Kaffee beim Bäcker mitnehmen?",
        b: "Gern, ich hatte heute früh nämlich noch gar kein richtiges Frühstück.",
        vi: "Trước cuộc họp tụi mình ghé tiệm bánh mua vội ly cà phê nhé? / Được quá, sáng nay mình cũng chưa kịp ăn sáng đàng hoàng gì cả.",
        art_s: "Nach _____ Frühstück fühle ich mich meistens deutlich konzentrierter.",
        art_ans: "dem",
        art_note: "'nach' luôn đi với Dativ; 'das Frühstück' chia thành 'dem Frühstück'.",
      },
      "B2-C1": {
        a: "Kommst du heute ausnahmsweise mal mit in die Kantine runter?",
        b: "Lieber später, nach meinem späten Frühstück bin ich ehrlich gesagt noch pappsatt.",
        vi: "Hôm nay bạn xuống căng-tin ăn cùng tụi mình một bữa nhé? / Để lát nữa đi, sau bữa sáng muộn lúc nãy thú thật mình vẫn no căng.",
        art_s: "Ohne _____ Frühstück gehe ich vor einer langen Zugfahrt ungern aus dem Haus.",
        art_ans: "das",
        art_note: "'ohne' đi với Akkusativ; 'das Frühstück' giữ nguyên 'das'.",
      },
    },
    bahnhof: {
      "B1-B2": {
        a: "Kommst du von hier aus eigentlich gut allein zum Gleis, oder soll ich dich begleiten?",
        b: "Kein Problem, ich kenne den Bahnhof inzwischen fast im Schlaf.",
        vi: "Từ đây bạn tự ra sân ga được chứ hay để mình đi cùng? / Không sao đâu, giờ mình rành nhà ga này như lòng bàn tay rồi.",
        art_s: "Gegenüber von _____ Bahnhof wartet bereits das Taxi auf uns.",
        art_ans: "dem",
        art_note: "'gegenüber von' đi với Dativ; 'der Bahnhof' chia thành 'dem Bahnhof'.",
      },
      "B2-C1": {
        a: "Wegen der Baustelle fahren die Busse heute eine ziemliche Umleitung, oder?",
        b: "Ja, allerdings halten sie jetzt direkt vor dem Haupteingang, sodass du den Bahnhof sogar schneller erreichst.",
        vi: "Vì công trình nên hôm nay xe buýt chạy vòng khá xa phải không? / Đúng rồi, nhưng giờ xe dừng ngay trước cổng chính nên bạn tới nhà ga còn nhanh hơn nữa.",
        art_s: "Durch _____ Bahnhof zu hetzen, macht mit schwerem Gepäck wirklich keinen Spaß.",
        art_ans: "den",
        art_note: "'durch' luôn đi với Akkusativ; 'der Bahnhof' chia thành 'den Bahnhof'.",
      },
    },
    regenschirm: {
      "B1-B2": {
        a: "Es tröpfelt schon wieder, hast du wenigstens eine Kapuze an deiner Jacke?",
        b: "Noch besser, ich habe mir heute früh extra einen stabilen Regenschirm eingesteckt.",
        vi: "Trời lại lất phất mưa rồi, ít ra áo khoác bạn có mũ chứ? / Còn hơn thế nữa, sáng nay mình đã cẩn thận nhét sẵn một chiếc ô chắc chắn rồi.",
        art_s: "Vergiss bloß nicht _____ Regenschirm im Restaurant mitzunehmen!",
        art_ans: "den",
        art_note: "'mitnehmen' lấy tân ngữ Akkusativ; 'der Regenschirm' chia thành 'den Regenschirm'.",
      },
      "B2-C1": {
        a: "Warum stellst du deinen Schirm draußen vor der Tür ab statt hier im Flur?",
        b: "Weil ein tropfender Regenschirm sonst innerhalb von Sekunden das ganze Parkett nass macht.",
        vi: "Sao bạn dựng ô ngoài cửa chứ không mang vào hành lang? / Vì chiếc ô đang nhỏ nước sẽ làm ướt sũng cả sàn gỗ chỉ trong vài giây.",
        art_s: "Mit _____ Regenschirm in der Hand lässt sich die Einkaufstüte kaum noch tragen.",
        art_ans: "dem",
        art_note: "'mit' đi với Dativ; 'der Regenschirm' chia thành 'dem Regenschirm'.",
      },
    },
    absacken: {
      "B1-B2": {
        a: "Warum greifst du denn plötzlich so fest nach der Armlehne im Flugzeug?",
        b: "Durch das Luftloch könnte die Maschine gleich wieder um ein paar Meter absacken.",
        vi: "Sao tự dưng bạn bấu chặt tay vịn máy bay thế? / Đi qua vùng nhiễu động máy bay có thể đột ngột tụt xuống vài mét đấy.",
      },
      "B2-C1": {
        a: "Die Mannschaft hat in der ersten Halbzeit stark gespielt, warum liegt sie jetzt zurück?",
        b: "Nach dem Gegentor ist das ganze Team mental völlig eingebrochen und wirkte kurz vor dem Absacken.",
        vi: "Hiệp một đội đá hay thế mà sao giờ lại bị dẫn bàn vậy? / Sau bàn thua cả đội xuống tinh thần thấy rõ và có dấu hiệu sa sút hẳn.",
      },
    },
    aufwachen: {
      "B1-B2": {
        a: "Du siehst heute Morgen ziemlich müde aus, hast du schlecht geschlafen?",
        b: "Total! Wegen des Lärms auf der Straße musste ich nachts dreimal aufwachen.",
        vi: "Sáng nay trông bạn phờ phạc thế, đêm qua ngủ không ngon à? / Kinh khủng luôn! Vì ngoài đường ồn quá nên đêm qua mình tỉnh giấc tới ba lần.",
      },
      "B2-C1": {
        a: "Hast du dir für deinen freien Samstag eigentlich wieder den Wecker gestellt?",
        b: "Auf keinen Fall, am Wochenende will ich endlich einmal von selbst ohne Wecker aufwachen.",
        vi: "Thứ Bảy được nghỉ mà bạn vẫn đặt báo thức nữa hả? / Đừng hòng, cuối tuần mình muốn tự tỉnh giấc một bữa không cần chuông báo thức.",
      },
    },
    ausprobieren: {
      "B1-B2": {
        a: "Wollen wir heute Abend wieder beim Italiener an der Ecke essen gehen?",
        b: "Können wir machen, oder wir könnten endlich mal das neue thailändische Restaurant nebenan ausprobieren.",
        vi: "Tối nay tụi mình lại ra quán Ý ở góc phố ăn nhé? / Cũng được, hoặc tụi mình thử luôn quán Thái mới mở ngay bên cạnh đi.",
      },
      "B2-C1": {
        a: "Bist du sicher, dass die neue Software im Arbeitsalltag wirklich Zeit spart?",
        b: "Bevor wir für alle Lizenzen kaufen, sollten wir sie erst eine Woche lang im kleinen Team ausprobieren.",
        vi: "Bạn chắc phần mềm mới đó dùng hằng ngày tiết kiệm thời gian thật chứ? / Trước khi mua bản quyền cho cả công ty thì mình nên dùng thử một tuần trong nhóm nhỏ đã.",
      },
    },
    verstehen: {
      "B1-B2": {
        a: "Entschuldigen Sie bitte, können Sie den letzten Satz noch einmal wiederholen?",
        b: "Gern, hier im Zug ist es ziemlich laut, da kann man einander wirklich kaum verstehen.",
        vi: "Xin lỗi, anh/chị có thể nhắc lại câu cuối vừa rồi được không? / Được chứ, trên tàu ồn quá nên đúng là rất khó nghe rõ nhau nói gì.",
      },
      "B2-C1": {
        a: "Warum reagiert Lukas seit gestern plötzlich so abweisend auf meinen Vorschlag?",
        b: "Vielleicht wollte er gar nicht unhöflich sein, sondern konnte deinen Standpunkt im Stress einfach nicht richtig verstehen.",
        vi: "Sao từ hôm qua Lukas bỗng phản ứng lạnh nhạt với đề xuất của mình thế? / Có khi cậu ấy không cố ý bất lịch sự đâu, chỉ là đang căng thẳng nên chưa hiểu hết góc nhìn của bạn.",
      },
    },
    erklären: {
      "B1-B2": {
        a: "Die neuen Regeln für das Parkticket am Automat sind mir irgendwie zu kompliziert.",
        b: "Kein Problem, komm kurz rüber, ich kann dir das in zwei Minuten ganz einfach erklären.",
        vi: "Quy định mới ở máy bán vé gửi xe thấy rắc rối sao ấy. / Không sao, qua đây mình giải thích ngắn gọn hai phút là bạn hiểu ngay.",
      },
      "B2-C1": {
        a: "Wie hat die Abteilungsleiterin die überraschende Umstrukturierung denn begründet?",
        b: "Ehrlich gesagt konnte sie selbst den Mitarbeitern die genauen Gründe kaum schlüssig erklären.",
        vi: "Trưởng phòng giải trình thế nào về đợt tái cơ cấu bất ngờ này? / Thú thật ngay cả với nhân viên, cô ấy cũng khó giải thích thuyết phục lý do cụ thể.",
      },
    },
    mitnehmen: {
      "B1-B2": {
        a: "Fährst du nach dem Sprachkurs direkt mit dem Auto Richtung Hauptbahnhof?",
        b: "Ja, steig gern ein, ich kann dich problemlos bis vor die Tür mitnehmen.",
        vi: "Học xong bạn lái xe thẳng về hướng ga trung tâm luôn à? / Ừ, lên xe đi, mình chở bạn tới tận cửa luôn cho tiện.",
      },
      "B2-C1": {
        a: "Brauchen wir für die Besichtigung im Museum eigentlich noch ausgedruckte Tickets?",
        b: "Digital reicht völlig, aber deinen Personalausweis solltest du zur Sicherheit trotzdem mitnehmen.",
        vi: "Đi tham quan bảo tàng tụi mình có cần mang vé in giấy không? / Vé điện tử là đủ rồi, nhưng cho chắc thì bạn vẫn nên mang theo căn cước.",
      },
    },
    vergessen: {
      "B1-B2": {
        a: "Mist, ich glaube, meine Schlüssel liegen noch drinnen auf der Kommode!",
        b: "Sag bloß nicht, du hast sie schon wieder vor dem Zuziehen der Tür vergessen.",
        vi: "Chết rồi, hình như chìa khóa vẫn để trên tủ bên trong nhà! / Đừng nói với mình là bạn lại quên trước khi đóng sập cửa nhé.",
      },
      "B2-C1": {
        a: "Denkst du bitte daran, dem Vermieter heute noch wegen der Heizung zu schreiben?",
        b: "Ich mache mir direkt eine Notiz ins Handy, sonst werde ich es bis heute Abend bestimmt wieder vergessen.",
        vi: "Nhớ hôm nay nhắn chủ nhà vụ lò sưởi giúp mình nhé? / Mình ghi chú ngay vào điện thoại đây, không tới tối lại quên khuấy mất.",
      },
    },
    eichhörnchen: {
      "B1-B2": {
        a: "Was raschelt denn da so schnell über uns in den Ästen der Eiche?",
        b: "Schau mal hoch, dort flitzt gerade ein kleines rotes Eichhörnchen mit einer Nuss vorbei.",
        vi: "Cái gì sột soạt nhanh thế trên cành sồi ngay trên đầu tụi mình vậy? / Ngước lên xem kìa, một chú sóc đỏ nhỏ vừa ôm hạt chạy vụt qua đấy.",
        art_s: "Im Herbst sieht man _____ Eichhörnchen fast jeden Morgen im Stadtpark.",
        art_ans: "das",
        art_note: "Mọi danh từ đuôi '-chen' luôn mang giống trung 'das', Akkusativ giữ nguyên 'das Eichhörnchen'.",
      },
      "B2-C1": {
        a: "Wieso legt dein Hund die Ohren plötzlich so aufmerksam nach vorn?",
        b: "Weil drüben am Zaun wieder ein flinkes Eichhörnchen den Stamm hochklettert.",
        vi: "Sao tự dưng con chó nhà bạn dựng tai chăm chú nhìn về phía trước thế? / Vì bên hàng rào lại có một con sóc nhanh thoăn thoắt trèo lên thân cây đấy.",
        art_s: "Mit _____ Eichhörnchen auf dem Foto hast du den perfekten Schnappschuss erwischt.",
        art_ans: "dem",
        art_note: "'mit' đi với Dativ; 'das Eichhörnchen' chuyển thành 'dem Eichhörnchen'.",
      },
    },
    wörterbuch: {
      "B1-B2": {
        a: "Weißt du zufällig auf Anhieb, was dieser juristische Begriff im Vertrag bedeutet?",
        b: "Nicht ganz genau, warte kurz, ich schaue schnell in meinem Wörterbuch nach.",
        vi: "Bạn có biết ngay thuật ngữ pháp lý này trong hợp đồng nghĩa là gì không? / Không chắc lắm, đợi xíu mình tra nhanh trong từ điển nhé.",
        art_s: "Ohne _____ Wörterbuch hätte ich den Fachtext gestern kaum verstanden.",
        art_ans: "das",
        art_note: "'ohne' đi với Akkusativ; 'das Wörterbuch' giữ nguyên 'das'.",
      },
      "B2-C1": {
        a: "Darf man bei der Prüfung eigentlich irgendwelche Hilfsmittel auf dem Tisch liegen lassen?",
        b: "Leider nein, selbst ein zweisprachiges Wörterbuch muss während der Klausur in der Tasche bleiben.",
        vi: "Trong phòng thi có được để tài liệu hỗ trợ gì trên bàn không nhỉ? / Tiếc là không, ngay cả từ điển song ngữ cũng phải cất gọn trong cặp khi thi.",
        art_s: "In _____ Wörterbuch stehen oft auch typische Beispiele aus der Umgangssprache.",
        art_ans: "dem",
        art_note: "'in' chỉ vị trí tĩnh (Wo?) đi với Dativ; 'das Wörterbuch' chia thành 'dem Wörterbuch'.",
      },
    },
    feierabend: {
      "B1-B2": {
        a: "Siehst du überhaupt noch auf die Uhr? Es ist gleich halb sieben!",
        b: "Stimmt, ich schicke nur noch diese eine Mail ab und mache dann endlich Feierabend.",
        vi: "Bạn có nhìn đồng hồ không đấy, sắp sáu giờ rưỡi rồi! / Ừ nhỉ, mình gửi nốt email này rồi nghỉ tay tan làm thôi.",
        art_s: "Nach _____ Feierabend treffe ich mich manchmal noch zum Sport.",
        art_ans: "dem",
        art_note: "'nach' luôn đi với Dativ; 'der Feierabend' chia thành 'dem Feierabend'.",
      },
      "B2-C1": {
        a: "Können wir die Budgetplanung noch vor dem Wochenende komplett durchrechnen?",
        b: "Heute wird das wohl nichts mehr, lass uns nach meinem wohlverdienten Feierabend morgen früh weitermachen.",
        vi: "Tụi mình có tính xong bảng ngân sách trước cuối tuần không? / Hôm nay chắc không kịp nữa đâu, để hết giờ làm nghỉ ngơi rồi sáng mai mình làm tiếp nhé.",
        art_s: "Ich freue mich schon den ganzen Tag auf _____ Feierabend.",
        art_ans: "den",
        art_note: "Cụm 'sich freuen auf' (chờ đón tương lai) đi với Akkusativ nên dùng 'den Feierabend'.",
      },
    },
    wohnung: {
      "B1-B2": {
        a: "Und, wie läuft deine Suche nach einem neuen Zuhause in der Stadt?",
        b: "Langsam wird es besser, morgen Nachmittag besichtige ich eine richtig ruhige Wohnung am Park.",
        vi: "Việc tìm chỗ ở mới trong thành phố của bạn tiến triển sao rồi? / Đang khá hơn rồi, chiều mai mình đi xem một căn hộ rất yên tĩnh sát công viên.",
        art_s: "In _____ Wohnung nebenan zieht nächste Woche eine junge Familie ein.",
        art_ans: "die",
        art_note: "'einziehen in' (chuyển động vào) đi với Akkusativ; 'die Wohnung' giữ nguyên 'die'.",
      },
      "B2-C1": {
        a: "Warum willst du aus dem Altbau eigentlich wegziehen, die Lage ist doch super?",
        b: "Die Lage stimmt, aber für zwei Personen wird unsere jetzige Wohnung im Homeoffice einfach zu eng.",
        vi: "Sao bạn lại muốn chuyển khỏi khu nhà cổ đó, vị trí đẹp thế cơ mà? / Vị trí ổn thật, nhưng làm việc ở nhà cho hai người thì căn hộ hiện tại chật quá rồi.",
        art_s: "Gegenüber von _____ Wohnung gibt es zum Glück gleich eine kleine Bäckerei.",
        art_ans: "der",
        art_note: "'gegenüber von' đi với Dativ; 'die Wohnung' chuyển thành 'der Wohnung'.",
      },
    },
    schlüssel: {
      "B1-B2": {
        a: "Warum stehst du denn schon seit fünf Minuten vor der Haustür im Regen?",
        b: "Ich krame meine ganze Tasche um, weil ich meinen verdammten Schlüssel nicht finde!",
        vi: "Sao bạn đứng trước cửa nhà dầm mưa năm phút nay thế? / Mình đang lục tung cả túi lên vì tìm không thấy cái chìa khóa đâu cả!",
        art_s: "Hast du _____ Schlüssel für den Keller wieder an den Haken gehängt?",
        art_ans: "den",
        art_note: "'hängen' có tân ngữ Akkusativ; 'der Schlüssel' chia thành 'den Schlüssel'.",
      },
      "B2-C1": {
        a: "Wer sperrt morgens eigentlich das Büro auf, wenn Frau Weber im Urlaub ist?",
        b: "Sie hat gestern noch schnell den zweiten Schlüssel an unseren Teamleiter übergeben.",
        vi: "Sáng ai mở cửa văn phòng khi chị Weber đi nghỉ phép vậy? / Hôm qua chị ấy đã kịp giao chiếc chìa khóa dự phòng cho trưởng nhóm rồi.",
        art_s: "Ohne _____ Schlüssel kommen wir leider nicht durch den Hintereingang.",
        art_ans: "den",
        art_note: "'ohne' luôn đi với Akkusativ; 'der Schlüssel' chia thành 'den Schlüssel'.",
      },
    },
    kaffee: {
      "B1-B2": {
        a: "Du gähnst ja schon wieder mitten in der Besprechung, alles okay bei dir?",
        b: "Ja, mir fehlt heute Morgen nur einfach eine richtig starke Tasse Kaffee zum Wachwerden.",
        vi: "Bạn lại ngáp giữa cuộc họp rồi kìa, ổn không đấy? / Ổn, sáng nay mình chỉ thiếu đúng một ly cà phê thật đậm cho tỉnh ngủ thôi.",
        art_s: "Magst du _____ Kaffee lieber schwarz oder mit etwas Hafermilch?",
        art_ans: "den",
        art_note: "'mögen' lấy tân ngữ Akkusativ; 'der Kaffee' chuyển thành 'den Kaffee'.",
      },
      "B2-C1": {
        a: "Soll ich gleich in der Kaffeeküche auch noch etwas für dich mitbestellen?",
        b: "Oh ja, bitte einen doppelten Espresso, nach so wenig Schlaf brauche ich dringend starken Kaffee.",
        vi: "Lát qua quầy pha chế mình gọi giúp bạn luôn gì nhé? / Ôi có chứ, cho mình một ly espresso đôi, ngủ ít quá giờ cần gấp cà phê đậm.",
        art_s: "Bei _____ Kaffee in Ruhe besprechen wir die Details deutlich entspannter.",
        art_ans: "dem",
        art_note: "'bei' luôn đi với Dativ; 'der Kaffee' chia thành 'dem Kaffee'.",
      },
    },
    entscheidung: {
      "B1-B2": {
        a: "Hast du das Jobangebot aus München inzwischen schon angenommen oder abgelehnt?",
        b: "Noch nicht, für eine so große Entscheidung brauche ich noch zwei Tage Bedenkzeit.",
        vi: "Bạn đã nhận hay từ chối lời mời làm việc ở Munich chưa? / Chưa đâu, với một quyết định lớn như vậy mình cần thêm hai ngày suy nghĩ đã.",
        art_s: "Nach _____ Entscheidung fühlte ich mich sofort viel ruhiger.",
        art_ans: "der",
        art_note: "'nach' đi với Dativ; danh từ đuôi '-ung' mang giống 'die', chia thành 'der Entscheidung'.",
      },
      "B2-C1": {
        a: "Meinst du wirklich, dein Bruder zieht den Umzug ins Ausland jetzt komplett durch?",
        b: "Ja, er wirkt erstaunlich gelassen und steht voll hinter seiner Entscheidung.",
        vi: "Bạn nghĩ em trai bạn sẽ quyết tâm chuyển ra nước ngoài sống hẳn thật à? / Ừ, cậu ấy điềm tĩnh đến bất ngờ và hoàn toàn kiên định với quyết định của mình.",
        art_s: "Ohne _____ Entscheidung des Vorstands dürfen wir den Vertrag noch nicht unterschreiben.",
        art_ans: "die",
        art_note: "'ohne' đi với Akkusativ; 'die Entscheidung' giữ nguyên 'die'.",
      },
    },
    geduld: {
      "B1-B2": {
        a: "Du übst jetzt schon seit drei Wochen jeden Tag Aussprache, verlierst du nicht manchmal die Lust?",
        b: "Manchmal schon, aber bei Fremdsprachen braucht man am Anfang einfach viel Geduld.",
        vi: "Bạn luyện phát âm mỗi ngày ba tuần nay rồi, có lúc nào thấy nản không? / Đôi khi cũng có, nhưng học ngoại ngữ lúc đầu đúng là cần rất nhiều kiên nhẫn.",
        art_s: "Ohne _____ Geduld kommt man im dichten Feierabendverkehr kaum ruhig an.",
        art_ans: "die",
        art_note: "'ohne' đi với Akkusativ; 'die Geduld' giữ nguyên 'die'.",
      },
      "B2-C1": {
        a: "Wie schaffst du es eigentlich, den ganzen Nachmittag so komplizierte Kundenanfragen zu beantworten?",
        b: "Irgendwann lernt man, dass Hektik nichts bringt und am Ende nur echte Geduld weiterhilft.",
        vi: "Làm sao cả buổi chiều bạn trả lời hàng loạt thắc mắc hóc búa của khách được hay vậy? / Rồi cũng quen thôi, vội vàng chẳng giải quyết được gì mà cuối cùng chỉ có sự kiên nhẫn thật sự mới hiệu quả.",
        art_s: "Mit _____ Geduld einer erfahrenen Lehrerin erklärte sie denselben Schritt noch einmal.",
        art_ans: "der",
        art_note: "'mit' đi với Dativ; 'die Geduld' chia thành 'der Geduld'.",
      },
    },
    überraschung: {
      "B1-B2": {
        a: "Warum versteckst du denn den Blumenstrauß so schnell hinter deinem Rücken?",
        b: "Psst, meine Schwester kommt gleich rein und das soll eine kleine Überraschung werden!",
        vi: "Sao bạn giấu vội bó hoa ra sau lưng thế? / Suỵt, em gái mình sắp vào rồi và đây là một bất ngờ nhỏ đấy!",
        art_s: "Über _____ Überraschung am Geburtstag hat sie sich riesig gefreut.",
        art_ans: "die",
        art_note: "'sich freuen über' đi với Akkusativ; 'die Überraschung' giữ nguyên 'die'.",
      },
      "B2-C1": {
        a: "Hat Paul überhaupt geahnt, dass alle alten Studienfreunde heute Abend vorbeikommen?",
        b: "Keine Spur, die gelungene Überraschung hat ihm für einen Moment komplett die Sprache verschlagen.",
        vi: "Paul có nghi ngờ chút nào chuyện bạn đại học cũ tới đông đủ tối nay không? / Không hề, màn bất ngờ thành công tới mức khiến cậu ấy đứng hình luôn vài giây.",
        art_s: "Nach _____ Überraschung im Garten saßen alle noch stundenlang zusammen.",
        art_ans: "der",
        art_note: "'nach' đi với Dativ; 'die Überraschung' chia thành 'der Überraschung'.",
      },
    },
    vorbereiten: {
      "B1-B2": {
        a: "Warum gehst du heute gar nicht mit in die Pause runter?",
        b: "Ich muss noch schnell ein paar Fragen für das Kundengespräch um elf vorbereiten.",
        vi: "Sao hôm nay bạn không xuống nghỉ giải lao cùng mọi người? / Mình còn phải chuẩn bị nhanh vài câu hỏi cho buổi trao đổi khách hàng lúc 11 giờ.",
      },
      "B2-C1": {
        a: "Wirklich beeindruckend, wie souverän du eben auf die kritischen Rückfragen reagiert hast!",
        b: "Danke, ich habe mich gestern Abend aber auch fast drei Stunden gründlich auf diesen Termin vorbereiten müssen.",
        vi: "Ấn tượng thật đấy, lúc nãy bạn xử lý mấy câu hỏi hóc búa tự tin quá! / Cảm ơn nhé, tối qua mình cũng phải chuẩn bị kỹ gần ba tiếng cho buổi hẹn này đấy.",
      },
    },
    entscheiden: {
      "B1-B2": {
        a: "Fährst du im August jetzt wirklich nach Norwegen oder doch lieber nach Italien?",
        b: "Ehrlich gesagt kann ich mich zwischen beiden Zielen noch immer nicht richtig entscheiden.",
        vi: "Tháng Tám này rốt cuộc bạn đi Na Uy hay vẫn thích đi Ý hơn? / Thú thật tới giờ mình vẫn chưa chốt dứt khoát được giữa hai điểm đến đó.",
      },
      "B2-C1": {
        a: "Warum zögert die Geschäftsführung beim neuen Standort eigentlich schon seit Wochen?",
        b: "Weil mehrere Verträge gleichzeitig auslaufen und man sich erst nach der Budgetprüfung final entscheiden will.",
        vi: "Sao ban giám đốc chần chừ vụ địa điểm mới mấy tuần nay vậy? / Vì nhiều hợp đồng hết hạn cùng lúc nên họ muốn kiểm toán ngân sách xong mới quyết định dứt điểm.",
      },
    },
    empfehlen: {
      "B1-B2": {
        a: "Ich bin neu hier in der Gegend und suche einen guten Zahnarzt, hast du einen Tipp?",
        b: "Klar, die Praxis direkt am Marktplatz kann ich dir aus eigener Erfahrung wirklich empfehlen.",
        vi: "Mình mới chuyển tới khu này đang tìm nha sĩ tốt, bạn biết chỗ nào không? / Có chứ, phòng khám ngay quảng trường chợ mình từng đi rồi, cực kỳ đáng tin cậy.",
      },
      "B2-C1": {
        a: "Welches Lehrbuch nutzt ihr im C1-Kurs eigentlich für idiomatische Redewendungen?",
        b: "Unser Dozent meinte, er könne für den Alltag vor allem aktuelle Hörbücher und Podcasts empfehlen.",
        vi: "Ở lớp C1 mọi người dùng giáo trình nào cho thành ngữ giao tiếp thế? / Thầy tụi mình bảo để nói tự nhiên hằng ngày thì thầy đặc biệt khuyên nghe sách nói và podcast thời sự.",
      },
    },
    einkaufen: {
      "B1-B2": {
        a: "Wir bekommen heute Abend spontan Besuch, haben wir überhaupt noch genug Getränke im Haus?",
        b: "Gute Frage, dann fahre ich nach der Arbeit lieber noch schnell im Supermarkt einkaufen.",
        vi: "Tối nay đột xuất có khách tới chơi, ở nhà còn đủ đồ uống không nhỉ? / Hỏi chuẩn đấy, vậy tan làm mình chạy qua siêu thị mua sắm nhanh một lượt.",
      },
      "B2-C1": {
        a: "Warum gehst du samstags eigentlich schon um sieben Uhr morgens auf den Wochenmarkt?",
        b: "Weil man vor dem großen Andrang ganz entspannt und ohne Warteschlangen einkaufen kann.",
        vi: "Sao thứ Bảy nào mới bảy giờ sáng bạn đã ra chợ phiên rồi thế? / Vì đi trước giờ đông đúc thì mua sắm thoải mái mà chẳng phải xếp hàng chờ lâu.",
      },
    },
    aufstehen: {
      "B1-B2": {
        a: "Wie schaffst du es bloß, im Winter bei Dunkelheit schon um sechs Uhr fit zu sein?",
        b: "Ganz ehrlich: Leicht fällt es mir nie, aber wegen der Frühschicht muss ich pünktlich aufstehen.",
        vi: "Làm sao mùa đông trời tối om sáu giờ sáng bạn đã tỉnh táo được hay vậy? / Thú thật chưa bao giờ thấy dễ cả, nhưng vì ca sáng nên vẫn phải dậy đúng giờ thôi.",
      },
      "B2-C1": {
        a: "Sollen wir morgen schon mit dem ersten Regionalzug um halb sieben losfahren?",
        b: "Uff, dann muss ich ja spätestens um fünf aufstehen, aber für den Ausflug in die Berge lohnt es sich.",
        vi: "Mai tụi mình bắt chuyến tàu vùng đầu tiên lúc 6 rưỡi sáng luôn nhé? / Ôi thế muộn nhất năm giờ mình phải dậy rồi, nhưng đi leo núi thì đáng lắm.",
      },
    },
  };

  const QUIZ_UNIVERSAL_ARTICLE_FRAMES = [
    ["Wir sprechen heute im Kurs über _____ {word}.", "akk"],
    ["Hast du schon einmal von _____ {word} gehört?", "dat"],
    ["In dem kurzen Artikel geht es um _____ {word}.", "akk"],
    ["Nach dem Gespräch habe ich noch lange an _____ {word} gedacht.", "akk"],
    ["Ich habe mir gestern eine kurze Notiz zu _____ {word} gemacht.", "dat"],
  ];

  const QUIZ_BAD_SUBSTRINGS = [
    "sexuell",
    "porn",
    "nazi",
    "hitler",
    "töten",
    "ermord",
    "selbstmord",
    "drogen",
    "vergewaltig",
  ];

  function textOverlapsSavedExamples(candidate, savedExamples) {
    const normCand = String(candidate || "").trim().toLowerCase().replace(/\s+/g, " ");
    if (!normCand) return true;
    const candTokens = new Set(normCand.match(/[a-zäöüß]+/g) || []);
    for (const ex of savedExamples) {
      if (normCand.includes(ex) || ex.includes(normCand)) return true;
      const exTokens = new Set(ex.match(/[a-zäöüß]+/g) || []);
      if (candTokens.size >= 4 && exTokens.size >= 4) {
        let shared = 0;
        for (const t of candTokens) if (exTokens.has(t)) shared += 1;
        if (shared / Math.max(candTokens.size, exTokens.size) >= 0.72) return true;
      }
    }
    return false;
  }

  function isCleanQuizSentence(sentence, savedExamples) {
    const s = String(sentence || "").trim();
    if (s.length < 22 || s.length > 155) return false;
    if (/[„“»«]/.test(s)) return false;
    const low = s.toLowerCase();
    if (QUIZ_BAD_SUBSTRINGS.some((bad) => low.includes(bad))) return false;
    if (/\b(daß|muß|mußte|wußte)\b/.test(low)) return false;
    if (/\b1[789]\d{2}\b/.test(low)) return false;
    if (textOverlapsSavedExamples(s, savedExamples)) return false;
    return true;
  }

  function normQuizSentence(sentence) {
    return String(sentence || "").trim().toLowerCase().replace(/\s+/g, " ");
  }

  function readQuizHistory() {
    const h = readStorage(KEYS.quizHistory, { recent_words: [], recent_sentences: [] });
    return {
      recent_words: Array.isArray(h?.recent_words) ? h.recent_words : [],
      recent_sentences: Array.isArray(h?.recent_sentences) ? h.recent_sentences : [],
    };
  }

  function recordQuizHistory(chosenWords, shownSentences, vocabSize) {
    const hist = readQuizHistory();
    const maxWords = vocabSize > 10 ? Math.min(24, Math.max(8, vocabSize - 2)) : Math.max(1, vocabSize - 1);
    const rw = [...hist.recent_words];
    for (const w of chosenWords || []) {
      const wk = String(w?.word || "").trim().toLowerCase();
      if (!wk) continue;
      const idx = rw.indexOf(wk);
      if (idx !== -1) rw.splice(idx, 1);
      rw.push(wk);
    }
    hist.recent_words = rw.slice(-maxWords);

    const rs = [...hist.recent_sentences];
    for (const s of shownSentences || []) {
      const ns = normQuizSentence(s);
      if (!ns) continue;
      const idx = rs.indexOf(ns);
      if (idx !== -1) rs.splice(idx, 1);
      rs.push(ns);
    }
    hist.recent_sentences = rs.slice(-48);
    writeStorage(KEYS.quizHistory, hist);
  }

  function pickDiverseQuizWords(words, count) {
    if (!words || !words.length) return [];
    const hist = readQuizHistory();
    const recentList = hist.recent_words;
    const recentSet = new Set(recentList);
    const posMap = new Map(recentList.map((wk, idx) => [wk, idx]));

    const fresh = words.filter((w) => !recentSet.has(String(w.word || "").trim().toLowerCase()));
    const recent = words
      .filter((w) => recentSet.has(String(w.word || "").trim().toLowerCase()))
      .sort(
        (a, b) =>
          (posMap.get(String(a.word || "").trim().toLowerCase()) ?? 0) -
          (posMap.get(String(b.word || "").trim().toLowerCase()) ?? 0)
      );

    const lowMid = shuffle(fresh.filter((w) => Number(w.mastery || 0) <= 2));
    const high = shuffle(fresh.filter((w) => Number(w.mastery || 0) >= 3));

    const lowQuota = Math.max(1, Math.round(count * 0.75));
    const chosen = [...lowMid.slice(0, lowQuota)];
    const chosenKeys = new Set(chosen.map((w) => String(w.word || "").trim().toLowerCase()));

    const remaining = count - chosen.length;
    if (remaining > 0 && high.length) {
      const takeHigh = Math.min(remaining, Math.max(1, count - lowQuota));
      for (const hw of high.slice(0, takeHigh)) {
        const wk = String(hw.word || "").trim().toLowerCase();
        if (!chosenKeys.has(wk)) {
          chosen.push(hw);
          chosenKeys.add(wk);
        }
      }
    }

    for (const w of [...lowMid, ...high, ...recent]) {
      if (chosen.length >= count) break;
      const wk = String(w.word || "").trim().toLowerCase();
      if (wk && !chosenKeys.has(wk)) {
        chosen.push(w);
        chosenKeys.add(wk);
      }
    }
    return shuffle(chosen);
  }

  async function fetchTatoebaSentences(word) {
    const q = String(word || "").trim();
    if (!q || q.includes(" ")) return [];
    const url = `https://api.tatoeba.org/unstable/sentences?lang=deu&q=${encodeURIComponent(q)}&word_count=5-22&sort=relevance&limit=15`;
    const data = await fetchJsonWithTimeout(url, {}, 4000);
    if (!data || !Array.isArray(data.data)) return [];
    const out = [];
    for (const item of data.data) {
      const txt = String(item?.text || "").trim().replace(/\s+/g, " ");
      if (txt) out.push({ sentence_de: txt, span: "" });
    }
    return out;
  }

  async function fetchWiktionaryQuizSentences(word) {
    const q = String(word || "").trim();
    if (!q || q.includes(" ")) return [];
    const cands = [q];
    if (q[0] === q[0].toLowerCase()) cands.push(q[0].toUpperCase() + q.slice(1));
    else if (q[0] === q[0].toUpperCase()) cands.push(q.toLowerCase());
    const url = `https://de.wiktionary.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&redirects=1&titles=${encodeURIComponent(Array.from(new Set(cands)).join("|"))}&format=json&origin=*`;
    const data = await fetchJsonWithTimeout(url, {}, 4000);
    if (!data?.query?.pages) return [];
    const out = [];
    for (const [pid, page] of Object.entries(data.query.pages)) {
      if (String(pid) === "-1") continue;
      const rev = page.revisions?.[0];
      const wikitext = rev?.slots?.main?.["*"] || rev?.["*"] || "";
      const startIdx = wikitext.indexOf("{{Sprache|Deutsch}}");
      if (startIdx === -1) continue;
      const sec = wikitext.slice(startIdx);
      const exMatch = sec.match(/\{\{Beispiele\}\}\s*\n([\s\S]*?)(?:\n\{\{|$)/);
      if (!exMatch) continue;
      for (const line of exMatch[1].split("\n")) {
        const tr = line.trim();
        if (!tr.startsWith(":") || tr.includes("Beispiele fehlen")) continue;
        let raw = tr
          .replace(/^:\[\d+[a-z]?\]\s*/, "")
          .replace(/<ref[^>]*>[\s\S]*?<\/ref>/g, "")
          .replace(/<ref[^/]*\/>/g, "")
          .replace(/\[\[[^\]|]+\|([^\]]+)\]\]/g, "$1")
          .replace(/\[\[([^\]]+)\]\]/g, "$1")
          .replace(/\{\{[^}]*\}\}/g, "");
        const italics = Array.from(raw.matchAll(/''([^']+)''/g))
          .map((m) => m[1].trim().replace(/^[ .,:;!?"]|[ .,:;!?"]$/g, ""))
          .filter(Boolean);
        const cleaned = raw.replace(/'''|''/g, "").replace(/\s+/g, " ").trim();
        if (!cleaned) continue;
        const span = italics.length === 1 && !italics[0].includes(" ") ? italics[0] : "";
        out.push({ sentence_de: cleaned, span });
      }
    }
    return out;
  }

  function selectTopCorpusSentences(w, candidates, maxCount = 5) {
    const word = String(w.word || "").trim();
    if (!word || word.includes(" ")) return [];
    const savedExamples = (w.examples || [])
      .map((ex) => String(ex?.de || "").trim().toLowerCase().replace(/\s+/g, " "))
      .filter(Boolean);
    const isNoun = ["der", "die", "das"].includes(w.article);
    const wLower = word.toLowerCase();
    const stem = wLower.length > 5 && /(en|er)$/.test(wLower) ? wLower.slice(0, -2) : wLower;
    const escWord = word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const exactRe = new RegExp(`(?<![A-Za-zÄÖÜäöüß])${escWord}(?![A-Za-zÄÖÜäöüß])`, "i");

    const scored = [];
    const seenNorms = new Set();

    for (const cand of candidates) {
      const sent = String(cand.sentence_de || "").trim();
      const ns = normQuizSentence(sent);
      if (!ns || seenNorms.has(ns) || !isCleanQuizSentence(sent, savedExamples)) continue;

      let matchedForm = "";
      let isInflected = false;
      let score = 0;

      const mExact = sent.match(exactRe);
      if (mExact) {
        matchedForm = mExact[0];
        score = isNoun && matchedForm[0] === matchedForm[0].toUpperCase() ? 110 : 100;
      } else {
        const span = String(cand.span || "").trim();
        if (span && !span.includes(" ")) {
          const escSpan = span.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          if (new RegExp(`(?<![A-Za-zÄÖÜäöüß])${escSpan}(?![A-Za-zÄÖÜäöüß])`).test(sent)) {
            matchedForm = span;
            isInflected = true;
            score = 65;
          }
        }
        if (!matchedForm && stem.length >= 4) {
          const escStem = stem.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          const infRe = new RegExp(`(?<![A-Za-zÄÖÜäöüß])${escStem}[a-zäöüß]{0,4}(?![A-Za-zÄÖÜäöüß])`, "i");
          const mInf = sent.match(infRe);
          if (mInf) {
            matchedForm = mInf[0];
            isInflected = matchedForm.toLowerCase() !== wLower;
            score = isInflected ? 50 : 95;
          }
        }
      }
      if (!matchedForm) continue;
      if (sent.length >= 35 && sent.length <= 110) score += 15;
      if (sent.includes("?") || sent.includes("!")) score += 5;

      const escMatched = matchedForm.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const blankPat = new RegExp(`(?<![A-Za-zÄÖÜäöüß])${escMatched}(?![A-Za-zÄÖÜäöüß])`);
      const blanked = sent.replace(blankPat, "_____");
      if (!blanked.includes("_____")) continue;

      seenNorms.add(ns);
      const [artS, artAns, artNote] = extractArticleSentenceFromCorpus(sent, w);
      scored.push({
        score,
        item: {
          source: "corpus",
          speaker_a: "",
          speaker_b_full: sent,
          speaker_b_blank: blanked,
          translation_vi: "",
          matched_form: matchedForm,
          is_inflected_blank: isInflected,
          art_sentence: artS,
          art_ans: artAns,
          art_note: artNote,
        },
      });
    }
    scored.sort((a, b) => b.score - a.score);
    return scored.slice(0, maxCount).map((x) => x.item);
  }

  function extractArticleSentenceFromCorpus(sentenceDe, w) {
    const art = String(w.article || "");
    const word = String(w.word || "").trim();
    if (!["der", "die", "das"].includes(art) || !word) return ["", "", ""];
    const esc = word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const m = sentenceDe.match(new RegExp(`\\b(der|die|das|den|dem|des|ein|eine|einen|einem|einer|eines)\\s+(${esc})\\b`, "i"));
    if (!m) return ["", "", ""];
    const normArt = m[1].toLowerCase();
    if (!["der", "die", "das", "den", "dem"].includes(normArt)) return ["", "", ""];
    const idx = sentenceDe.toLowerCase().indexOf(m[0].toLowerCase());
    if (idx === -1) return ["", "", ""];
    const blanked = sentenceDe.slice(0, idx) + "_____" + sentenceDe.slice(idx + m[1].length);
    const note = `Câu thực tế: danh từ '${art} ${word}' đi với mạo từ '${normArt}' trong ngữ cảnh này.`;
    return [blanked, normArt, note];
  }

  async function fetchGeminiQuizBatch(words, level, apiKey) {
    if (!apiKey || !words.length) return {};
    const lines = words.slice(0, 8).map((w) => {
      const exList = (w.examples || []).map((e) => String(e?.de || "").trim()).filter(Boolean);
      return `- ${w.word} (${w.part_of_speech || ""}, ${w.meaning_vi || ""}); KHÔNG lặp lại ví dụ: ${JSON.stringify(exList)}`;
    });
    const prompt =
      `Bạn là người bản xứ Đức. Hãy tạo hội thoại ngắn 2 lượt (A hỏi/nhận xét, B trả lời) tự nhiên, đúng nghĩa thực tế hằng ngày ở trình độ ${level} cho từng từ tiếng Đức sau.\n` +
      `Yêu cầu BẮT BUỘC:\n` +
      `1. speaker_b PHẢI chứa đúng từ gốc (hoặc dạng chia của từ) một cách tự nhiên, tuyệt đối không gượng ép hay vô nghĩa.\n` +
      `2. Trả về đúng blank_form là chuỗi chữ chính xác xuất hiện trong speaker_b để đục lỗ.\n` +
      `3. KHÔNG lặp lại bất kỳ câu ví dụ đã liệt kê.\n` +
      `4. Nếu là danh từ có der/die/das, kèm thêm art_sentence chứa '_____ <từ>' ở một câu thực tế khác dùng đúng der/die/das/den/dem, art_ans và art_note (tiếng Việt).\n` +
      `Chỉ trả về JSON hợp lệ: {"items": [{"word": "...", "speaker_a": "...", "speaker_b": "...", "blank_form": "...", "translation_vi": "...", "art_sentence": "...", "art_ans": "...", "art_note": "..."}]}\n\n` +
      `Danh sách từ:\n${lines.join("\n")}`;
    const resp = await geminiGenerate(prompt, apiKey);
    if (!resp || !Array.isArray(resp.items)) return {};
    const result = {};
    const wordMap = Object.fromEntries(words.map((w) => [String(w.word || "").trim().toLowerCase(), w]));
    for (const it of resp.items) {
      const wk = String(it?.word || "").trim().toLowerCase();
      const wObj = wordMap[wk];
      if (!wObj) continue;
      const spA = String(it.speaker_a || "").trim();
      const spB = String(it.speaker_b || "").trim();
      const blankForm = String(it.blank_form || "").trim() || wObj.word;
      const savedEx = (wObj.examples || []).map((e) => String(e?.de || "").trim().toLowerCase().replace(/\s+/g, " "));
      if (!spA || !spB || !spB.toLowerCase().includes(blankForm.toLowerCase())) continue;
      if (textOverlapsSavedExamples(spB, savedEx)) continue;
      const esc = blankForm.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const spBBlank = spB.replace(new RegExp(`(?<![A-Za-zÄÖÜäöüß])${esc}(?![A-Za-zÄÖÜäöüß])`), "_____");
      if (!spBBlank.includes("_____")) continue;
      result[wk] = {
        source: "gemini",
        speaker_a: spA,
        speaker_b_full: spB,
        speaker_b_blank: spBBlank,
        translation_vi: String(it.translation_vi || "").trim(),
        matched_form: blankForm,
        is_inflected_blank: blankForm.toLowerCase() !== wk,
        art_sentence: String(it.art_sentence || "").trim(),
        art_ans: String(it.art_ans || "").trim(),
        art_note: String(it.art_note || "").trim(),
      };
    }
    return result;
  }

  function buildBankVariants(w, preferredLevel) {
    const wStr = String(w.word || "").trim();
    const wk = wStr.toLowerCase();
    const byLvl = QUIZ_DIALOGUE_BANK[wk];
    if (!byLvl) return [];
    const orderedLevels = [preferredLevel, ...["B1-B2", "B2-C1"].filter((l) => l !== preferredLevel)];
    const out = [];
    for (const lKey of orderedLevels) {
      const entry = byLvl[lKey];
      if (!entry) continue;
      const spBFull = entry.b;
      const esc = wStr.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const wbPat = new RegExp(`\\b${esc}\\b`, "i");
      const spBBlank = wbPat.test(spBFull) ? spBFull.replace(wbPat, "_____") : spBFull.replace(new RegExp(esc, "i"), "_____");
      out.push({
        source: "bank",
        speaker_a: entry.a,
        speaker_b_full: spBFull,
        speaker_b_blank: spBBlank,
        translation_vi: entry.vi,
        matched_form: wStr,
        is_inflected_blank: false,
        art_sentence: entry.art_s || "",
        art_ans: entry.art_ans || "",
        art_note: entry.art_note || "",
      });
    }
    return out;
  }

  async function resolveCorpusVariants(w) {
    const word = String(w.word || "").trim();
    if (!word || word.includes(" ")) return [];
    const tatoCands = await fetchTatoebaSentences(word);
    const combined = [...tatoCands];
    if (selectTopCorpusSentences(w, combined, 5).length < 3) {
      const wiktCands = await fetchWiktionaryQuizSentences(word);
      combined.push(...wiktCands);
    }
    return selectTopCorpusSentences(w, combined, 5);
  }

  function extractCachedVariants(cacheObj, wk) {
    const raw = cacheObj[wk];
    if (!raw) return [];
    if (Array.isArray(raw.variants)) return raw.variants;
    if (raw.speaker_b_full) return [raw];
    return [];
  }

  async function pickFreshVariant(variants, recentSentences) {
    if (!variants || !variants.length) {
      return {
        source: "none",
        speaker_a: "",
        speaker_b_full: "",
        speaker_b_blank: "",
        translation_vi: "",
        matched_form: "",
        is_inflected_blank: false,
        art_sentence: "",
        art_ans: "",
        art_note: "",
      };
    }
    const recentSet = new Set(recentSentences || []);
    const unseen = variants.filter((v) => !recentSet.has(normQuizSentence(v.speaker_b_full)));
    let chosen;
    if (unseen.length) {
      chosen = unseen[Math.floor(Math.random() * unseen.length)];
    } else {
      const posMap = new Map((recentSentences || []).map((s, i) => [s, i]));
      chosen = [...variants].sort(
        (a, b) => (posMap.get(normQuizSentence(a.speaker_b_full)) ?? -1) - (posMap.get(normQuizSentence(b.speaker_b_full)) ?? -1)
      )[0];
    }
    let cacheUpdated = false;
    if (chosen.source === "corpus" && !chosen.translation_vi) {
      const vi = await fetchMyMemory(chosen.speaker_b_full, "vi", "de");
      if (vi) {
        chosen.translation_vi = vi;
        cacheUpdated = true;
      }
    }
    return { item: { ...chosen }, cacheUpdated };
  }

  async function resolveQuizItemsBatch(words, level, settings) {
    const lvl = level === "B2-C1" ? "B2-C1" : "B1-B2";
    const hist = readQuizHistory();
    const recentSentsSet = new Set(hist.recent_sentences);
    const cache = readStorage(KEYS.quizCorpusCache, {});
    let cacheDirty = false;
    const variantsByKey = {};
    let wordsNeedingFetch = [];

    for (const w of words) {
      const wStr = String(w.word || "").trim();
      const wk = wStr.toLowerCase();
      if (!wk || variantsByKey[wk]) continue;
      const pool = [...buildBankVariants(w, lvl)];
      // Support both new `wk` key and legacy `${lvl}:${wk}` key seamlessly
      const cachedList = [
        ...extractCachedVariants(cache, wk),
        ...extractCachedVariants(cache, `B1-B2:${wk}`),
        ...extractCachedVariants(cache, `B2-C1:${wk}`),
      ];
      const existingNorms = new Set(pool.map((v) => normQuizSentence(v.speaker_b_full)));
      for (const cv of cachedList) {
        const ns = normQuizSentence(cv.speaker_b_full);
        if (ns && !existingNorms.has(ns)) {
          pool.push(cv);
          existingNorms.add(ns);
        }
      }
      variantsByKey[wk] = pool;
      const hasUnseen = pool.some((v) => !recentSentsSet.has(normQuizSentence(v.speaker_b_full)));
      if ((!pool.length || !hasUnseen) && !wStr.includes(" ") && !extractCachedVariants(cache, wk).length) {
        wordsNeedingFetch.push(w);
      }
    }

    if (wordsNeedingFetch.length && settings?.gemini_api_key) {
      const gemItems = await fetchGeminiQuizBatch(wordsNeedingFetch, lvl, settings.gemini_api_key);
      const stillMissing = [];
      for (const w of wordsNeedingFetch) {
        const wk = String(w.word || "").trim().toLowerCase();
        if (gemItems[wk]) {
          const curArr = extractCachedVariants(cache, wk);
          cache[wk] = { variants: [...curArr, gemItems[wk]].slice(0, 6) };
          variantsByKey[wk].push(gemItems[wk]);
          cacheDirty = true;
        } else {
          stillMissing.push(w);
        }
      }
      wordsNeedingFetch = stillMissing;
    }

    const singleUncached = wordsNeedingFetch.filter((w) => !String(w.word || "").trim().includes(" "));
    if (singleUncached.length) {
      const fetched = await Promise.all(
        singleUncached.map(async (w) => [String(w.word || "").trim().toLowerCase(), await resolveCorpusVariants(w)])
      );
      for (const [wk, cItems] of fetched) {
        if (!cItems.length) continue;
        const existingNorms = new Set((variantsByKey[wk] || []).map((v) => normQuizSentence(v.speaker_b_full)));
        const freshItems = cItems.filter((ci) => !existingNorms.has(normQuizSentence(ci.speaker_b_full)));
        if (freshItems.length) {
          const curArr = extractCachedVariants(cache, wk);
          cache[wk] = { variants: [...curArr, ...freshItems].slice(0, 6) };
          variantsByKey[wk] = [...(variantsByKey[wk] || []), ...freshItems];
          cacheDirty = true;
        }
      }
    }

    const resolved = {};
    for (const w of words) {
      const wk = String(w.word || "").trim().toLowerCase();
      if (!wk || resolved[wk]) continue;
      const picked = await pickFreshVariant(variantsByKey[wk] || [], hist.recent_sentences);
      if (picked.cacheUpdated) cacheDirty = true;
      resolved[wk] = picked.item;
    }

    if (cacheDirty) {
      const entries = Object.entries(cache);
      const pruned = entries.length > 200 ? Object.fromEntries(entries.slice(-200)) : cache;
      writeStorage(KEYS.quizCorpusCache, pruned);
    }

    return resolved;
  }

  function buildQuestionForType(idx, qType, w, lvl, dlg, posWordsPool, posMeaningsPool, shownSentences) {
    const [role] = classifyStoryWord(w);
    const target = String(w.word || "").trim();

    if (qType === "article" && ["der", "die", "das"].includes(w.article) && !target.includes(" ")) {
      let artS = dlg.art_sentence || "";
      let artAns = dlg.art_ans || "";
      let artNote = dlg.art_note || "";
      if (!artS || !artAns) {
        const recentSents = new Set(readQuizHistory().recent_sentences);
        const unusedFrames = QUIZ_UNIVERSAL_ARTICLE_FRAMES.filter(
          (fr) => !recentSents.has(normQuizSentence(fr[0].replace(/\{word\}/g, target)))
        );
        const poolFrames = unusedFrames.length ? unusedFrames : QUIZ_UNIVERSAL_ARTICLE_FRAMES;
        const [tplFrame, kase] = poolFrames[Math.floor(Math.random() * poolFrames.length)];
        artS = tplFrame.replace(/\{word\}/g, target);
        artAns = declineNoun(w.article, target, kase, true).split(" ")[0];
        const caseLabel = { nom: "Nominativ", akk: "Akkusativ", dat: "Dativ" }[kase] || kase;
        artNote = `Danh từ '${w.article} ${target}' ở cách ${caseLabel} dùng mạo từ '${artAns}'.`;
      }
      const allCases = ["der", "die", "das", "den", "dem"];
      const distractors = shuffle(allCases.filter((o) => o !== artAns)).slice(0, 3);
      const options = shuffle([artAns, ...distractors]);
      const fullS = artS.replace("_____", artAns);
      shownSentences.push(fullS);
      return {
        id: idx,
        type: "article",
        level: lvl,
        word_id: w.id,
        prompt: "Chọn mạo từ đúng ngữ pháp và đúng cách trong câu thực tế sau:",
        sentence_blank: artS,
        sentence_full: fullS,
        word: target,
        meaning_vi: w.meaning_vi,
        translation_vi: dlg.translation_vi || "",
        grammar_note: artNote,
        options,
        answer: artAns,
        mnemonic: w.mnemonic || "",
      };
    }

    if (qType === "listening") {
      const hasArt = ["der", "die", "das"].includes(w.article);
      const reqArt = Boolean(lvl === "B2-C1" && hasArt);
      const expected = reqArt ? `${w.article} ${target}` : target;
      const spA = dlg.speaker_a || "";
      const spB = dlg.speaker_b_full || "";
      const audioDialogue = spA && spB ? `${spA} ${spB}` : spB ? spB : target;
      const transcript = spA && spB ? `A: ${spA}\nB: ${spB}` : spB ? spB : target;
      if (spB) shownSentences.push(spB);
      return {
        id: idx,
        type: "listening",
        level: lvl,
        word_id: w.id,
        prompt: reqArt
          ? "Nghe đoạn hội thoại tiếng Đức (không hiện chữ) và gõ lại mạo từ gốc (der/die/das) + từ mục tiêu:"
          : "Nghe câu/hội thoại tiếng Đức (không hiện chữ) và gõ lại chính xác từ mục tiêu:",
        audio_dialogue: audioDialogue,
        audio_target: target,
        dialogue_transcript: transcript,
        translation_vi: dlg.translation_vi || "",
        word: target,
        article: w.article || "",
        meaning_vi: w.meaning_vi,
        require_article: reqArt,
        speed: lvl === "B2-C1" ? 1.05 : 0.95,
        answer: expected,
        mnemonic: w.mnemonic || "",
      };
    }

    if (qType === "flashcard") {
      if (dlg.speaker_b_full) shownSentences.push(dlg.speaker_b_full);
      return {
        id: idx,
        type: "flashcard",
        level: lvl,
        word_id: w.id,
        word: target,
        article: w.article || "",
        ipa: w.ipa || "",
        meaning_vi: w.meaning_vi,
        mnemonic: w.mnemonic || "",
        context_de: dlg.speaker_b_full || "",
        context_vi: dlg.translation_vi || "",
      };
    }

    if (qType === "dialogue" && dlg.source !== "none" && dlg.speaker_b_blank) {
      const requireTyping = Boolean(lvl === "B2-C1" && idx % 2 === 1);
      const isInflected = Boolean(dlg.is_inflected_blank);
      const matchedForm = dlg.matched_form || target;
      const acceptedAnswers = [target];
      if (matchedForm && matchedForm.toLowerCase() !== target.toLowerCase()) {
        acceptedAnswers.push(matchedForm);
      }

      let options = [];
      if (!requireTyping) {
        const samePos = posWordsPool[role].filter((x) => x.toLowerCase() !== target.toLowerCase());
        const fallbackPool = Object.values(posWordsPool).flat().filter((x) => x.toLowerCase() !== target.toLowerCase());
        const pool = samePos.length >= 3 ? samePos : Array.from(new Set([...samePos, ...fallbackPool]));
        options = shuffle([target, ...shuffle(pool).slice(0, 3)]);
      }

      const hasSpeakerA = Boolean(dlg.speaker_a);
      let promptStr = "Chọn từ tiếng Đức tự nhiên nhất để hoàn thành đoạn hội thoại:";
      if (requireTyping) {
        promptStr = hasSpeakerA
          ? "Tự gõ từ tiếng Đức phù hợp nhất để hoàn thành đoạn hội thoại:"
          : "Tự gõ từ tiếng Đức phù hợp nhất để hoàn thành câu thực tế sau:";
      } else if (isInflected) {
        promptStr = "Chọn từ gốc (Grundform) phù hợp nhất với ngữ cảnh câu thực tế sau:";
      } else if (!hasSpeakerA) {
        promptStr = "Chọn từ tiếng Đức tự nhiên nhất để hoàn thành câu thực tế sau:";
      }

      shownSentences.push(dlg.speaker_b_full);
      return {
        id: idx,
        type: "dialogue",
        level: lvl,
        word_id: w.id,
        word: target,
        article: w.article || "",
        prompt: promptStr,
        speaker_a: dlg.speaker_a || "",
        speaker_b_blank: dlg.speaker_b_blank,
        speaker_b_full: dlg.speaker_b_full,
        translation_vi: dlg.translation_vi || "",
        meaning_vi: w.meaning_vi,
        matched_form: matchedForm,
        is_inflected_blank: isInflected,
        accepted_answers: acceptedAnswers,
        require_typing: requireTyping,
        options,
        answer: target,
        mnemonic: w.mnemonic || "",
      };
    }

    // Meaning question (explicit or safe fallback)
    const samePos = posMeaningsPool[role].filter((m) => m.toLowerCase() !== w.meaning_vi.toLowerCase());
    const fallbackPool = Object.values(posMeaningsPool).flat().filter((m) => m.toLowerCase() !== w.meaning_vi.toLowerCase());
    const pool = samePos.length >= 3 ? samePos : Array.from(new Set([...samePos, ...fallbackPool]));
    const optionsM = shuffle([w.meaning_vi, ...shuffle(pool).slice(0, 3)]);
    const hasCtx = qType === "meaning" && dlg.source && dlg.source !== "none" && Boolean(dlg.speaker_b_full);
    if (hasCtx) shownSentences.push(dlg.speaker_b_full);
    return {
      id: idx,
      type: "meaning",
      level: lvl,
      word_id: w.id,
      prompt: hasCtx
        ? "Dựa vào câu hội thoại thực tế dưới đây, từ được nhấn mạnh có nghĩa là gì?"
        : "Chọn nghĩa tiếng Việt chính xác của từ sau:",
      word: target,
      article: w.article || "",
      speaker_a: hasCtx ? dlg.speaker_a : "",
      speaker_b_full: hasCtx ? dlg.speaker_b_full : target,
      translation_vi: hasCtx ? dlg.translation_vi : "",
      options: optionsM,
      answer: w.meaning_vi,
      mnemonic: w.mnemonic || "",
    };
  }

  async function generateQuiz(mode = "mixed", count = 8, level = "B1-B2") {
    const savedWords = readStorage(KEYS.words, []);
    if (!savedWords.length) {
      return {
        mode,
        level,
        questions: [],
        message: "Sổ từ của bạn đang trống. Hãy tra và lưu ít nhất 1 từ trước khi làm Quiz nhé!",
      };
    }
    const dict = await loadCuratedDictionary();
    const lvl = level === "B2-C1" ? "B2-C1" : "B1-B2";
    const limit = Math.max(1, Math.min(20, Number(count || 8)));
    const settings = getSettings(true);

    const posWordsPool = { noun: [], verb: [], adj: [], adv: [] };
    const posMeaningsPool = { noun: [], verb: [], adj: [], adv: [] };
    for (const src of [...savedWords, ...dict]) {
      const [role] = classifyStoryWord(src);
      const wt = String(src.word || "").trim();
      const mt = String(src.meaning_vi || "").trim();
      if (wt && !wt.includes(" ") && !posWordsPool[role].includes(wt)) posWordsPool[role].push(wt);
      if (mt && !posMeaningsPool[role].includes(mt)) posMeaningsPool[role].push(mt);
    }

    const shownSentences = [];

    if (mode === "article") {
      let nouns = savedWords.filter((w) => ["der", "die", "das"].includes(w.article) && !String(w.word || "").trim().includes(" "));
      let msg = "";
      if (!nouns.length) {
        nouns = dict.filter((c) => ["der", "die", "das"].includes(c.article)).slice(0, limit).map((c) => ({ ...c, id: null }));
        msg = "Bạn chưa lưu danh từ nào có der/die/das, nên hệ thống dùng tạm danh từ mẫu để bạn luyện tập.";
      }
      const chosen = pickDiverseQuizWords(nouns, limit);
      const resolvedMap = await resolveQuizItemsBatch(chosen, lvl, settings);
      const questions = chosen.map((w, idx) =>
        buildQuestionForType(
          idx + 1,
          "article",
          w,
          lvl,
          resolvedMap[String(w.word || "").trim().toLowerCase()] || {},
          posWordsPool,
          posMeaningsPool,
          shownSentences
        )
      );
      recordQuizHistory(chosen, shownSentences, savedWords.length);
      return { mode, level: lvl, message: msg, questions };
    }

    if (["listening", "flashcard", "meaning", "dialogue"].includes(mode)) {
      const chosen = pickDiverseQuizWords(savedWords, limit);
      const resolvedMap = await resolveQuizItemsBatch(chosen, lvl, settings);
      const questions = chosen.map((w, idx) =>
        buildQuestionForType(
          idx + 1,
          mode,
          w,
          lvl,
          resolvedMap[String(w.word || "").trim().toLowerCase()] || {},
          posWordsPool,
          posMeaningsPool,
          shownSentences
        )
      );
      recordQuizHistory(chosen, shownSentences, savedWords.length);
      return { mode, level: lvl, message: "", questions };
    }

    // Default "mixed": diverse blend of dialogue, listening, article, and meaning
    const chosen = pickDiverseQuizWords(savedWords, limit);
    const resolvedMap = await resolveQuizItemsBatch(chosen, lvl, settings);
    const nounIndices = chosen
      .map((w, i) => (["der", "die", "das"].includes(w.article) && !String(w.word || "").trim().includes(" ") ? i : -1))
      .filter((i) => i !== -1);
    const assignedTypes = new Array(chosen.length).fill("");
    const artQuota = chosen.length >= 4 ? Math.min(nounIndices.length, Math.max(1, Math.round(chosen.length * 0.2))) : 0;
    for (const ni of nounIndices.slice(0, artQuota)) {
      assignedTypes[ni] = "article";
    }
    const cycle = ["dialogue", "listening", "meaning", "dialogue", "listening", "dialogue"];
    let cIdx = 0;
    for (let i = 0; i < chosen.length; i += 1) {
      if (!assignedTypes[i]) {
        assignedTypes[i] = cycle[cIdx % cycle.length];
        cIdx += 1;
      }
    }

    const questions = shuffle(
      chosen.map((w, i) =>
        buildQuestionForType(
          i + 1,
          assignedTypes[i],
          w,
          lvl,
          resolvedMap[String(w.word || "").trim().toLowerCase()] || {},
          posWordsPool,
          posMeaningsPool,
          shownSentences
        )
      )
    ).map((q, i) => ({ ...q, id: i + 1 }));

    recordQuizHistory(chosen, shownSentences, savedWords.length);
    return { mode: "mixed", level: lvl, message: "", questions };
  }

  function stripHtmlTags(raw) {
    return String(raw || "")
      .replace(/&quot;/g, '"')
      .replace(/&#39;|&apos;/g, "'")
      .replace(/&amp;/g, "&")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&nbsp;/g, " ")
      .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
      .replace(/<[^>]+>/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function chunkPressParagraphs(rawBlocks, maxParas = 4) {
    const chunks = [];
    for (const block of rawBlocks || []) {
      const clean = stripHtmlTags(block);
      if (clean.length < 28) continue;
      if (/^(Von\s+[A-ZÄÖÜ]|Stand:|dpa\/|AFP\/|Reuters\/)/.test(clean) && clean.length < 85) continue;
      if (clean.length <= 450) {
        chunks.push(clean);
      } else {
        const sentences = clean.split(/(?<=[.!?])\s+(?=[A-ZÄÖÜ"„])/);
        let cur = "";
        for (const sent of sentences) {
          if (cur && cur.length + 1 + sent.length > 450) {
            chunks.push(cur.trim());
            cur = sent;
          } else {
            cur = cur ? `${cur} ${sent}`.trim() : sent;
          }
        }
        if (cur && cur.length >= 20) chunks.push(cur.trim());
      }
      if (chunks.length >= maxParas) break;
    }
    return chunks.slice(0, maxParas);
  }

  function buildGermanWordRegex(word, globalFlag = false) {
    const clean = String(word || "").trim();
    if (!clean || clean.includes(" ") || clean.length < 3) return null;
    const low = clean.toLowerCase();
    const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const variants = [esc(low)];
    if (low.length >= 5) {
      for (const [base, umlaut] of [
        ["haus", "häus"],
        ["baum", "bäum"],
        ["mann", "männ"],
        ["land", "länd"],
        ["buch", "büch"],
      ]) {
        if (low.includes(base)) variants.push(esc(low.replaceAll(base, umlaut)));
      }
      if (low.length >= 6 && low.endsWith("en")) {
        const stem = low.slice(0, -2);
        if (stem.length >= 4) variants.push(`${esc(stem)}[a-zäöüß]{0,4}`);
      }
      const alt = Array.from(new Set(variants)).join("|");
      return new RegExp(
        `(?<![A-Za-zÄÖÜäöüß])(?:${alt})[a-zäöüß]*(?![A-Za-zÄÖÜäöüß])`,
        globalFlag ? "gi" : "i"
      );
    }
    return new RegExp(
      `(?<![A-Za-zÄÖÜäöüß])${esc(low)}[a-zäöüß]{0,3}(?![A-Za-zÄÖÜäöüß])`,
      globalFlag ? "gi" : "i"
    );
  }

  function matchSavedWordsInText(text, savedWords) {
    const matched = [];
    const seen = new Set();
    for (const w of savedWords || []) {
      const wStr = String(w?.word || "").trim();
      const rx = buildGermanWordRegex(wStr, false);
      if (!rx) continue;
      if (rx.test(String(text || ""))) {
        const key = wStr.toLowerCase();
        if (seen.has(key)) continue;
        seen.add(key);
        matched.push({
          id: w.id,
          word: wStr,
          article: w.article || "",
          meaning_vi: w.meaning_vi,
          mnemonic: w.mnemonic || "",
          ipa: w.ipa || "",
        });
      }
    }
    return matched;
  }

  function selectParagraphsAroundMatches(paras, savedWords, maxParas, focusWord = "") {
    if (!Array.isArray(paras) || paras.length <= maxParas) return paras || [];
    const focusRx = focusWord ? buildGermanWordRegex(focusWord, false) : null;
    const allRxs = (savedWords || [])
      .map((w) => buildGermanWordRegex(w?.word || "", false))
      .filter(Boolean);

    let hitIndices = [];
    if (focusRx) {
      hitIndices = paras
        .map((p, idx) => (focusRx.test(p) ? idx : -1))
        .filter((idx) => idx !== -1);
    }
    if (!hitIndices.length && allRxs.length) {
      hitIndices = paras
        .map((p, idx) => (allRxs.some((rx) => rx.test(p)) ? idx : -1))
        .filter((idx) => idx !== -1);
    }
    if (!hitIndices.length) return paras.slice(0, maxParas);

    const firstHit = hitIndices[0];
    if (firstHit < maxParas) return paras.slice(0, maxParas);
    if (maxParas <= 2) return [paras[0], paras[firstHit]].slice(0, maxParas);

    const tailSlots = maxParas - 1;
    let start = Math.max(1, firstHit - Math.floor(tailSlots / 2));
    const end = Math.min(paras.length, start + tailSlots);
    start = Math.max(1, end - tailSlots);
    return [paras[0], ...paras.slice(start, end)];
  }

  async function fetchTagesschauCandidates(topic) {
    const ressortMap = {
      inland: "inland",
      wissen: "wissen",
      wirtschaft: "wirtschaft",
      ausland: "ausland",
    };
    const ressort = ressortMap[topic] || "";
    const url = ressort
      ? `https://www.tagesschau.de/api2u/news?ressort=${ressort}`
      : "https://www.tagesschau.de/api2u/homepage";
    const data = await fetchJsonWithTimeout(url, {}, 5000);
    if (!data || !Array.isArray(data.news)) return [];
    const out = [];
    for (const it of data.news.slice(0, 14)) {
      const title = stripHtmlTags(it?.title || "");
      const detailsUrl = String(it?.details || "").trim();
      const shareUrl = String(it?.shareURL || it?.detailsweb || "").trim();
      const teaser = stripHtmlTags(it?.firstSentence || "");
      if (!title || !detailsUrl || (it.type && it.type !== "story")) continue;
      out.push({
        source_key: "tagesschau",
        source_name: "Tagesschau (ARD)",
        title_de: title,
        source_url: shareUrl || detailsUrl,
        details_url: detailsUrl,
        preview: teaser,
        raw_blocks: teaser ? [teaser] : [],
      });
    }
    return out;
  }

  async function hydrateTagesschauArticle(cand, maxParas) {
    if (!cand?.details_url) return null;
    const det = await fetchJsonWithTimeout(cand.details_url, {}, 5000);
    if (!det || !Array.isArray(det.content)) return null;
    const textBlocks = det.content
      .filter((c) => c && c.type === "text" && c.value)
      .map((c) => String(c.value));
    const paras = chunkPressParagraphs(textBlocks, maxParas);
    return paras.length ? paras : null;
  }

  async function fetchDwCandidates(topic, maxParas) {
    const codeMap = {
      inland: "top",
      wissen: "sci",
      kultur: "cul",
      wirtschaft: "eco",
      ausland: "all",
    };
    const code = codeMap[topic] || "all";
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 5000);
    try {
      const resp = await fetch(`https://rss.dw.com/xml/rss-de-${code}`, { signal: controller.signal });
      if (!resp.ok) return [];
      const xmlText = await resp.text();
      const doc = new DOMParser().parseFromString(xmlText, "text/xml");
      const items = Array.from(doc.querySelectorAll("item")).slice(0, 14);
      const out = [];
      for (const item of items) {
        const title = stripHtmlTags(item.querySelector("title")?.textContent || "");
        const link = String(item.querySelector("link")?.textContent || "").trim();
        const desc = item.querySelector("description")?.textContent || "";
        const enc = item.getElementsByTagName("content:encoded")?.[0]?.textContent || "";
        const paras = chunkPressParagraphs(enc ? [enc, desc] : [desc], maxParas);
        if (title && paras.length) {
          out.push({
            source_key: "dw",
            source_name: "DW · Deutsche Welle",
            title_de: title,
            source_url: link,
            details_url: "",
            preview: paras.join(" "),
            raw_blocks: paras,
          });
        }
      }
      return out;
    } catch (_) {
      return [];
    } finally {
      clearTimeout(timer);
    }
  }

  async function fetchZdfCandidates(maxParas) {
    const url = "https://api.rss2json.com/v1/api.json?rss_url=https://www.zdf.de/rss/zdf/nachrichten";
    const data = await fetchJsonWithTimeout(url, {}, 5000);
    if (!data || data.status !== "ok" || !Array.isArray(data.items)) return [];
    const out = [];
    for (const it of data.items.slice(0, 12)) {
      const title = stripHtmlTags(it?.title || "");
      const link = String(it?.link || "").trim();
      const content = String(it?.content || it?.description || "");
      const paras = chunkPressParagraphs([content], maxParas);
      if (title && paras.length) {
        out.push({
          source_key: "zdf",
          source_name: "ZDFheute",
          title_de: title,
          source_url: link,
          details_url: "",
          preview: paras.join(" "),
          raw_blocks: paras,
        });
      }
    }
    return out;
  }

  async function fetchTagesschauSearchCandidates(keyword) {
    const q = encodeURIComponent(String(keyword || "").trim());
    if (!q) return [];
    const data = await fetchJsonWithTimeout(
      `https://www.tagesschau.de/api2u/search/?searchText=${q}&pageSize=12`,
      {},
      5000
    );
    if (!data || !Array.isArray(data.searchResults)) return [];
    const out = [];
    for (const it of data.searchResults) {
      if (!it || it.type !== "story" || !it.details) continue;
      const title = stripHtmlTags(it.title || "");
      const detailsUrl = String(it.details || "").trim();
      const shareUrl = String(it.shareURL || it.detailsweb || "").trim();
      const teaser = stripHtmlTags(it.firstSentence || "");
      if (!title || !detailsUrl) continue;
      out.push({
        source_key: "tagesschau",
        source_name: "Tagesschau (ARD)",
        title_de: title,
        source_url: shareUrl || detailsUrl,
        details_url: detailsUrl,
        preview: teaser,
        raw_blocks: teaser ? [teaser] : [],
      });
    }
    return out;
  }

  async function fetchWikinewsCandidates(keyword, maxParas = 20) {
    const cleanKw = String(keyword || "").trim();
    if (!cleanKw) return [];
    const searchUrl = `https://de.wikinews.org/w/api.php?action=query&list=search&srsearch=${encodeURIComponent(cleanKw)}&srlimit=5&format=json&origin=*`;
    const sData = await fetchJsonWithTimeout(searchUrl, {}, 5000);
    const hits = sData?.query?.search || [];
    if (!hits.length) return [];

    const out = [];
    for (const hit of hits.slice(0, 3)) {
      const title = String(hit?.title || "").trim();
      if (!title) continue;
      const extUrl = `https://de.wikinews.org/w/api.php?action=query&titles=${encodeURIComponent(title)}&prop=extracts|info&inprop=url&explaintext=1&format=json&origin=*`;
      const eData = await fetchJsonWithTimeout(extUrl, {}, 5000);
      const pages = eData?.query?.pages || {};
      for (const page of Object.values(pages)) {
        const extract = String(page?.extract || "").trim();
        const fullurl = String(page?.fullurl || "").trim();
        if (!extract || !fullurl) continue;
        const lines = extract.split(/\r?\n/);
        const bodyBlocks = [];
        for (const line of lines) {
          const s = line.trim();
          if (s.startsWith("==")) {
            const lowS = s.toLowerCase();
            if (["quellen", "weblinks", "einzelnachweise", "siehe auch"].some((k) => lowS.includes(k))) {
              break;
            }
            continue;
          }
          if (s.length >= 50) bodyBlocks.push(s);
        }
        const paras = chunkPressParagraphs(bodyBlocks, maxParas);
        if (paras.length) {
          out.push({
            source_key: "wikinews",
            source_name: "Wikinews Deutsch",
            title_de: stripHtmlTags(title),
            source_url: fullurl,
            details_url: "",
            preview: paras.join(" "),
            raw_blocks: paras,
          });
        }
      }
    }
    return out;
  }

  function pickVocabSearchWords(savedWords, targetWordId = "auto", recentWordIds = []) {
    const valid = (savedWords || []).filter((w) => {
      const word = String(w?.word || "").trim();
      return word && !word.includes(" ") && word.length >= 3;
    });
    if (!valid.length || String(targetWordId) === "none") return [];

    if (!["", "auto", "null", "undefined"].includes(String(targetWordId))) {
      const tid = Number(targetWordId);
      const exact = valid.find((w) => Number(w.id) === tid);
      if (exact) return [exact];
    }

    const recentSet = new Set((recentWordIds || []).map((x) => Number(x)));
    const scored = valid.map((w) => ({
      w,
      inRecent: recentSet.has(Number(w.id)) ? 1 : 0,
      mastery: Number(w.mastery || 0),
      rand: Math.random(),
    }));
    scored.sort((a, b) => a.inRecent - b.inRecent || a.mastery - b.mastery || a.rand - b.rand);
    return scored.slice(0, 5).map((x) => x.w);
  }

  async function generateStory(payload) {
    const savedWords = readStorage(KEYS.words, []);
    const existingStories = readStorage(KEYS.stories, []);
    const source = String(payload?.source || "all").trim() || "all";
    const topic = String(payload?.topic || "all").trim() || "all";
    const lengthMode = ["full", "B1"].includes(payload?.length || payload?.level) ? "full" : "short";
    const maxParas = lengthMode === "full" ? 7 : 4;
    const targetWordId = payload?.target_word_id ?? "auto";

    const seenUrls = new Set(existingStories.map((s) => String(s?.source_url || "").trim()).filter(Boolean));
    const seenTitles = new Set(existingStories.map((s) => String(s?.title_de || "").trim().toLowerCase()).filter(Boolean));
    const recentWordIds = existingStories.slice(0, 3).flatMap((s) => s?.word_ids || []);

    let sourceOrder;
    if (["tagesschau", "dw", "zdf"].includes(source)) {
      sourceOrder = [source, ...["tagesschau", "dw", "zdf"].filter((s) => s !== source)];
    } else {
      const lastSrc = String(existingStories[0]?.source_name || "").toLowerCase();
      if (lastSrc.includes("tagesschau")) sourceOrder = ["dw", "zdf", "tagesschau"];
      else if (lastSrc.includes("dw")) sourceOrder = ["zdf", "tagesschau", "dw"];
      else sourceOrder = ["tagesschau", "dw", "zdf"];
    }

    const searchWords = pickVocabSearchWords(savedWords, targetWordId, recentWordIds);
    const specificMode = !["", "auto", "none", "null", "undefined"].includes(String(targetWordId));

    let chosenArticle = null;
    let chosenParas = [];

    async function hydrateAndSlice(cand, focusKw = "") {
      const rawParas =
        cand.source_key === "tagesschau"
          ? await hydrateTagesschauArticle(cand, 20)
          : cand.raw_blocks || [];
      if (!rawParas || !rawParas.length) return null;
      const sliced = selectParagraphsAroundMatches(rawParas, savedWords, maxParas, focusKw);
      const fullCandText = `${cand.title_de} ${sliced.join(" ")}`;
      if (focusKw) {
        const rx = buildGermanWordRegex(focusKw, false);
        if (rx && !rx.test(fullCandText)) return null;
      } else if (!matchSavedWordsInText(fullCandText, savedWords).length) {
        return null;
      }
      return sliced;
    }

    // Phase 1: Vocab-targeted press search
    if (searchWords.length) {
      if (["dw", "zdf"].includes(source)) {
        const cands =
          source === "dw"
            ? await fetchDwCandidates(topic, maxParas)
            : await fetchZdfCandidates(maxParas);
        const fresh = cands.filter(
          (c) => !seenUrls.has(c.source_url) && !seenTitles.has(c.title_de.toLowerCase())
        );
        const pool = fresh.length ? fresh : cands;
        const focusKw = specificMode ? searchWords[0].word : "";
        const matchPool = specificMode ? [searchWords[0]] : savedWords;
        pool.sort(
          (a, b) =>
            matchSavedWordsInText(`${b.title_de} ${b.preview}`, matchPool).length -
            matchSavedWordsInText(`${a.title_de} ${a.preview}`, matchPool).length
        );
        for (const cand of pool.slice(0, 4)) {
          const sliced = await hydrateAndSlice(cand, focusKw);
          if (sliced) {
            chosenArticle = cand;
            chosenParas = sliced;
            break;
          }
        }
      }

      if (!chosenArticle) {
        for (const sw of searchWords.slice(0, 4)) {
          const kw = String(sw.word || "").trim();
          const cands = await fetchTagesschauSearchCandidates(kw);
          const fresh = cands.filter(
            (c) => !seenUrls.has(c.source_url) && !seenTitles.has(c.title_de.toLowerCase())
          );
          for (const cand of fresh) {
            const sliced = await hydrateAndSlice(cand, kw);
            if (sliced) {
              chosenArticle = cand;
              chosenParas = sliced;
              break;
            }
          }
          if (chosenArticle) break;
        }
      }

      if (!chosenArticle) {
        for (const sw of searchWords.slice(0, 3)) {
          const kw = String(sw.word || "").trim();
          const cands = await fetchWikinewsCandidates(kw, 20);
          const fresh = cands.filter(
            (c) => !seenUrls.has(c.source_url) && !seenTitles.has(c.title_de.toLowerCase())
          );
          for (const cand of fresh.length ? fresh : cands) {
            const sliced = await hydrateAndSlice(cand, kw);
            if (sliced) {
              chosenArticle = cand;
              chosenParas = sliced;
              break;
            }
          }
          if (chosenArticle) break;
        }
      }
    }

    // Phase 2: General live press fallback
    if (!chosenArticle) {
      for (const src of sourceOrder) {
        let cands = [];
        if (src === "tagesschau") cands = await fetchTagesschauCandidates(topic);
        else if (src === "dw") cands = await fetchDwCandidates(topic, maxParas);
        else cands = await fetchZdfCandidates(maxParas);

        const fresh = cands.filter(
          (c) => !seenUrls.has(c.source_url) && !seenTitles.has(c.title_de.toLowerCase())
        );
        const pool = fresh.length ? fresh : cands;
        if (!pool.length) continue;

        pool.sort(
          (a, b) =>
            matchSavedWordsInText(`${b.title_de} ${b.preview}`, savedWords).length -
            matchSavedWordsInText(`${a.title_de} ${a.preview}`, savedWords).length
        );

        for (const cand of pool.slice(0, 4)) {
          const paras =
            cand.source_key === "tagesschau"
              ? await hydrateTagesschauArticle(cand, maxParas)
              : cand.raw_blocks || [];
          if (paras && paras.length) {
            chosenArticle = cand;
            chosenParas = paras;
            break;
          }
        }
        if (chosenArticle) break;
      }
    }

    if (!chosenArticle || !chosenParas.length) {
      throw new Error("Không thể tải bài báo từ Tagesschau, DW, ZDF hoặc Wikinews lúc này. Hãy kiểm tra kết nối mạng và thử lại.");
    }

    const fullDe = `${chosenArticle.title_de} ${chosenParas.join(" ")}`;
    const targetWords = matchSavedWordsInText(fullDe, savedWords);

    const [titleVi, ...paraVis] = await Promise.all([
      fetchMyMemory(chosenArticle.title_de, "vi", "de"),
      ...chosenParas.map((p) => fetchMyMemory(p, "vi", "de")),
    ]);

    const paragraphs = chosenParas.map((pDe, idx) => ({
      de: pDe,
      vi: paraVis[idx] || "",
    }));

    const nextId = existingStories.reduce((m, s) => Math.max(m, Number(s.id || 0)), 0) + 1;
    const savedStory = {
      id: nextId,
      title_de: chosenArticle.title_de,
      title_vi: titleVi || chosenArticle.title_de,
      topic,
      level: chosenArticle.source_name,
      source_name: chosenArticle.source_name,
      source_url: chosenArticle.source_url,
      word_ids: targetWords.map((tw) => tw.id).filter(Boolean),
      target_words: targetWords,
      paragraphs,
      source: "press",
      created_at: nowIso(),
    };
    writeStorage(KEYS.stories, [savedStory, ...existingStories].slice(0, 30));
    return savedStory;
  }

  window.DeutschClientBackend = {
    async handle(url, options = {}) {
      await ensureSeeded();
      const method = String(options.method || "GET").toUpperCase();
      const body = options.body ? JSON.parse(options.body) : {};
      const cleanUrl = url.split("?")[0];

      if (cleanUrl === "/api/health") {
        return { ok: true, mode: "static" };
      }
      if (cleanUrl === "/api/words" && method === "GET") {
        return { words: readStorage(KEYS.words, []) };
      }
      if (cleanUrl === "/api/words" && method === "POST") {
        if (!body.word || !body.meaning_vi) throw new Error("Thiếu từ hoặc nghĩa tiếng Việt.");
        const words = readStorage(KEYS.words, []);
        const ts = nowIso();
        const existingIdx = words.findIndex(
          (w) =>
            w.word.toLowerCase() === String(body.word).trim().toLowerCase() &&
            String(w.article || "").toLowerCase() === String(body.article || "").trim().toLowerCase()
        );
        if (existingIdx !== -1) {
          words[existingIdx] = { ...words[existingIdx], ...body, updated_at: ts };
          writeStorage(KEYS.words, words);
          return { word: words[existingIdx] };
        }
        const nextId = words.reduce((m, w) => Math.max(m, Number(w.id || 0)), 0) + 1;
        const created = {
          id: nextId,
          word: String(body.word).trim(),
          article: String(body.article || "").trim(),
          plural: body.plural || "",
          part_of_speech: body.part_of_speech || "",
          ipa: body.ipa || "",
          level: body.level || "A1",
          meaning_vi: String(body.meaning_vi).trim(),
          meaning_en: body.meaning_en || "",
          breakdown: body.breakdown || "",
          examples: body.examples || [],
          mnemonic: body.mnemonic || "",
          image_url: body.image_url || "",
          images: body.images || [],
          video_url: body.video_url || "",
          native_audio_url: body.native_audio_url || "",
          mastery: 0,
          times_reviewed: 0,
          times_correct: 0,
          created_at: ts,
          updated_at: ts,
        };
        writeStorage(KEYS.words, [created, ...words]);
        return { word: created };
      }
      if (cleanUrl.startsWith("/api/words/")) {
        const id = Number(cleanUrl.split("/").pop());
        const words = readStorage(KEYS.words, []);
        const idx = words.findIndex((w) => w.id === id);
        if (idx === -1) throw new Error("Không tìm thấy từ vựng.");
        if (method === "GET") return { word: words[idx] };
        if (method === "PUT") {
          words[idx] = { ...words[idx], ...body, updated_at: nowIso() };
          writeStorage(KEYS.words, words);
          return { word: words[idx] };
        }
        if (method === "DELETE") {
          writeStorage(KEYS.words, words.filter((w) => w.id !== id));
          return { deleted: true };
        }
      }
      if (cleanUrl === "/api/stats") return getStats();
      if (cleanUrl === "/api/settings" && method === "GET") return getSettings(false);
      if (cleanUrl === "/api/settings" && method === "POST") {
        const cur = readStorage(KEYS.settings, {
          gemini_api_key: "",
          tts_speed: 0.95,
          tts_voice: "",
          quiz_level: "B1-B2",
          b2c1_unlocked: false,
        });
        if ("gemini_api_key" in body && !String(body.gemini_api_key || "").includes("••••")) {
          cur.gemini_api_key = String(body.gemini_api_key || "").trim();
        }
        if ("tts_speed" in body) cur.tts_speed = Number(body.tts_speed || 0.95);
        if ("tts_voice" in body) cur.tts_voice = String(body.tts_voice || "");
        if ("quiz_level" in body && ["B1-B2", "B2-C1"].includes(body.quiz_level)) {
          cur.quiz_level = body.quiz_level;
        }
        writeStorage(KEYS.settings, cur);
        return getSettings(false);
      }
      if (cleanUrl === "/api/export") {
        return {
          app: "DeutschStudio",
          exported_at: nowIso(),
          words: readStorage(KEYS.words, []),
          stories: readStorage(KEYS.stories, []),
        };
      }
      if (cleanUrl === "/api/import" && method === "POST") {
        const list = Array.isArray(body.words) ? body.words : [];
        let added = 0;
        let updated = 0;
        for (const item of list) {
          if (!item?.word || !item?.meaning_vi) continue;
          const had = Boolean(findSavedWord(item.word, item.article || ""));
          await this.handle("/api/words", { method: "POST", body: JSON.stringify(item) });
          if (had) updated += 1;
          else added += 1;
        }
        return { added, updated };
      }
      if (cleanUrl === "/api/seed" && method === "POST") {
        const dict = await loadCuratedDictionary();
        let added = 0;
        for (const entry of dict) {
          if (added >= 12) break;
          if (!findSavedWord(entry.word, entry.article || "")) {
            await this.handle("/api/words", { method: "POST", body: JSON.stringify(entry) });
            added += 1;
          }
        }
        return { added };
      }
      if (cleanUrl === "/api/lookup" && method === "POST") {
        return handleLookup(body.query || "");
      }
      if (cleanUrl === "/api/quiz/generate" && method === "POST") {
        const curSettings = getSettings(false);
        const lvl = body.level || curSettings.quiz_level || "B1-B2";
        return generateQuiz(body.mode || "mixed", body.count || 8, lvl);
      }
      if (cleanUrl === "/api/quiz/submit" && method === "POST") {
        const results = Array.isArray(body.results) ? body.results : [];
        const words = readStorage(KEYS.words, []);
        for (const r of results) {
          if (!r.word_id) continue;
          const w = words.find((x) => x.id === Number(r.word_id));
          if (!w) continue;
          w.times_reviewed = Number(w.times_reviewed || 0) + 1;
          if (r.correct) {
            w.mastery = Math.min(5, Number(w.mastery || 0) + 1);
            w.times_correct = Number(w.times_correct || 0) + 1;
          } else {
            w.mastery = Math.max(0, Number(w.mastery || 0) - 1);
          }
          w.updated_at = nowIso();
        }
        writeStorage(KEYS.words, words);
        const quizzes = readStorage(KEYS.quizzes, []);
        const total = results.length;
        const correct = results.filter((r) => r.correct).length;
        const accuracy = total ? Math.round((correct / total) * 100) : 0;
        const curSettings = readStorage(KEYS.settings, {
          gemini_api_key: "",
          tts_speed: 0.95,
          tts_voice: "",
          quiz_level: "B1-B2",
          b2c1_unlocked: false,
        });
        const normLevel = ["B1-B2", "B2-C1"].includes(body.level) ? body.level : (curSettings.quiz_level || "B1-B2");
        let leveledUp = false;
        let nextLevel = normLevel;
        if (normLevel === "B1-B2" && accuracy >= 70 && total >= 3) {
          leveledUp = true;
          nextLevel = "B2-C1";
          curSettings.quiz_level = "B2-C1";
          curSettings.b2c1_unlocked = true;
          writeStorage(KEYS.settings, curSettings);
        }
        const session = {
          id: quizzes.length + 1,
          mode: body.mode || "dialogue",
          level: normLevel,
          total_questions: total,
          correct_answers: correct,
          created_at: nowIso(),
        };
        writeStorage(KEYS.quizzes, [session, ...quizzes]);
        return {
          summary: {
            session_id: session.id,
            mode: session.mode,
            level: normLevel,
            total_questions: total,
            correct_answers: correct,
            accuracy,
            leveled_up: leveledUp,
            next_level: nextLevel,
          },
          stats: getStats(),
        };
      }
      if (cleanUrl === "/api/sync/apply" && method === "POST") {
        const incomingWords = Array.isArray(body.words) ? body.words : [];
        const usedIds = new Set();
        let nextId = incomingWords.reduce((m, w) => Math.max(m, Number(w?.id || 0)), 0) + 1;
        const normalizedWords = incomingWords
          .filter((w) => w && w.word && w.meaning_vi)
          .map((w) => {
            let wid = Number(w.id || 0);
            if (!wid || usedIds.has(wid)) {
              wid = nextId;
              nextId += 1;
            }
            usedIds.add(wid);
            return { ...w, id: wid };
          });
        writeStorage(KEYS.words, normalizedWords);

        if (Array.isArray(body.stories)) {
          const usedStoryIds = new Set();
          let nextSid = body.stories.reduce((m, s) => Math.max(m, Number(s?.id || 0)), 0) + 1;
          const normStories = body.stories.slice(0, 50).map((s) => {
            let sid = Number(s?.id || 0);
            if (!sid || usedStoryIds.has(sid)) {
              sid = nextSid;
              nextSid += 1;
            }
            usedStoryIds.add(sid);
            return { ...s, id: sid };
          });
          writeStorage(KEYS.stories, normStories);
        }

        const curSettings = readStorage(KEYS.settings, {
          gemini_api_key: "",
          tts_speed: 0.95,
          tts_voice: "",
          quiz_level: "B1-B2",
          b2c1_unlocked: false,
        });
        if ("b2c1_unlocked" in body) {
          curSettings.b2c1_unlocked = Boolean(curSettings.b2c1_unlocked || body.b2c1_unlocked);
        }
        if ("quiz_level" in body && ["B1-B2", "B2-C1"].includes(body.quiz_level)) {
          curSettings.quiz_level = curSettings.b2c1_unlocked && body.quiz_level === "B2-C1"
            ? "B2-C1"
            : body.quiz_level;
        }
        writeStorage(KEYS.settings, curSettings);

        return { words: readStorage(KEYS.words, []), stats: getStats() };
      }
      if (cleanUrl === "/api/stories" && method === "GET") {
        return { stories: readStorage(KEYS.stories, []) };
      }
      if (cleanUrl === "/api/stories/generate" && method === "POST") {
        return { story: await generateStory(body) };
      }
      if (cleanUrl.startsWith("/api/stories/") && method === "DELETE") {
        const id = Number(cleanUrl.split("/").pop());
        const stories = readStorage(KEYS.stories, []);
        writeStorage(KEYS.stories, stories.filter((s) => s.id !== id));
        return { deleted: true };
      }
      throw new Error(`Endpoint không được hỗ trợ ở chế độ tĩnh: ${cleanUrl}`);
    },
  };
})();
