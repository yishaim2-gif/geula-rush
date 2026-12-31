// World configuration, roads, vehicles, missions, radio stations & witty Hebrew/English lines

export const WORLD_HALF_X = 165;
export const WORLD_HALF_Z = 135;

// East-West streets (center Z, width in meters, Hebrew & English name)
export const H_ROADS = [
  { name: 'רחוב הישיבה • Yeshiva Ln', z: -102, width: 15 },
  { name: 'שדרות מלכי ישראל • Malchei Yisrael', z: -48, width: 18 },
  { name: 'רחוב רבי עקיבא • Rabbi Akiva Ave', z: 6, width: 18 },
  { name: 'רחוב שמואל הנביא • Shmuel HaNavi', z: 58, width: 14 },
  { name: 'דרך חזון איש • Chazon Ish Rd', z: 106, width: 15 },
];

// North-South streets (center X, width in meters)
export const V_ROADS = [
  { name: 'רחוב מערב • West Border', x: -130, width: 15 },
  { name: 'רחוב יחזקאל • Yechezkel St', x: -68, width: 17 },
  { name: 'סמטת מאה שערים • Mea Shearim Alley', x: -14, width: 13 },
  { name: 'כביש כיכר שבת • Kikar Shabbat Rd', x: 46, width: 18 },
  { name: 'רחוב תורה ועבודה • Torah VeAvodah', x: 100, width: 14 },
  { name: 'רחוב מזרח • East Border', x: 142, width: 14 },
];

export const VEHICLE_SPECS = {
  minivan: {
    name: 'מאזדה 5 משפחתית',
    shortName: 'מאזדה 5',
    length: 4.9,
    width: 2.15,
    height: 1.78,
    maxSpeed: 31,
    reverseSpeed: 12,
    accel: 22,
    brake: 36,
    turnRate: 2.25,
    grip: 7.2,
    canGemach: true,
    canMinyan: true,
    horn: 'minivan',
    colors: [0xd2d8de, 0x3b5882, 0xf2eee6, 0x7b3f47],
  },
  taxi: {
    name: 'מונית גאולה ותיקה',
    shortName: 'מונית',
    length: 4.6,
    width: 2.0,
    height: 1.52,
    maxSpeed: 34,
    reverseSpeed: 13,
    accel: 25,
    brake: 39,
    turnRate: 2.55,
    grip: 7.6,
    canGemach: false,
    canMinyan: true,
    horn: 'taxi',
    colors: [0xf5f1e6],
  },
  van: {
    name: 'ואן מאפייה ושליחויות',
    shortName: 'ואן שליחויות',
    length: 5.8,
    width: 2.28,
    height: 2.45,
    maxSpeed: 27,
    reverseSpeed: 10,
    accel: 17,
    brake: 32,
    turnRate: 1.95,
    grip: 6.8,
    canGemach: true,
    canMinyan: true,
    horn: 'van',
    colors: [0xf6f3ec, 0xe8ddc6],
  },
  bus: {
    name: 'אוטובוס קו 402',
    shortName: 'קו 402',
    length: 10.6,
    width: 2.65,
    height: 3.15,
    maxSpeed: 23,
    reverseSpeed: 8,
    accel: 11.5,
    brake: 28,
    turnRate: 1.32,
    grip: 6.0,
    canGemach: true,
    canMinyan: true,
    horn: 'bus',
    colors: [0x2e7d54, 0x2d649d],
  },
  ebike: {
    name: 'אופניים חשמליים טורבו',
    shortName: 'אופניים חשמליים',
    length: 2.2,
    width: 0.78,
    height: 1.25,
    maxSpeed: 24,
    reverseSpeed: 6,
    accel: 26,
    brake: 34,
    turnRate: 3.15,
    grip: 10.0,
    canGemach: false,
    canMinyan: false,
    horn: 'ebike',
    colors: [0x2b9e96, 0x353b44, 0xd87432],
  },
  inspector: {
    name: 'רכב פיקוח עירוני',
    shortName: 'פיקוח עירוני',
    length: 4.8,
    width: 2.1,
    height: 1.62,
    maxSpeed: 30,
    reverseSpeed: 12,
    accel: 22,
    brake: 36,
    turnRate: 2.4,
    grip: 7.5,
    canGemach: false,
    canMinyan: false,
    horn: 'megaphone',
    colors: [0xf6f7fa],
  },
};

export const MISSION_META = {
  challah: {
    id: 'challah',
    key: '1',
    title: 'מבצע ערב שבת',
    subtitle: 'Erev Shabbat Rush',
    timeLimit: 105,
    reward: 600,
    color: 0xf29c2b,
    hex: '#f29c2b',
    desc: 'העמסו חלות חמות וקוגל ממאפיית זלמן וספקו ל-3 משפחות לפני צפירת שבת!',
  },
  minyan: {
    id: 'minyan',
    key: '2',
    title: 'מרוץ למניין',
    subtitle: 'The Minyan Run',
    timeLimit: 95,
    reward: 550,
    color: 0x3a7be0,
    hex: '#3a7be0',
    desc: 'אספו ברכב מרווח את יוסי, מנדל וחיים והגיעו לבית מדרש אור שלום בזמן!',
  },
  gemach: {
    id: 'gemach',
    key: '3',
    title: 'שליחות גמ"ח',
    subtitle: 'Gemach Delivery',
    timeLimit: 115,
    reward: 500,
    color: 0x2ea866,
    hex: '#2ea866',
    desc: 'הובילו 6 כיסאות ו-2 שולחנות על הגגון לשטייבל הגבעה בזהירות בלי להפיל!',
  },
};

export const RADIO_STATIONS = [
  { id: 'klezmer', name: 'קול גאולה FM 98.4', genre: 'קלזמר שמח', bpm: 122 },
  { id: 'niggun', name: 'ניגונים 101.2', genre: 'ניגון חסידי', bpm: 92 },
  { id: 'shabbat', name: 'ערב שבת ביט 104.5', genre: 'קצב חגיגי', bpm: 108 },
  { id: 'off', name: 'רדיו כבוי', genre: 'שקט', bpm: 0 },
];

export const PEDESTRIAN_LINES = [
  'אוי וויי, לאט!',
  'זהירות על הקוגל!',
  'שבת נכנסת עוד מעט!',
  'אדוני, שמור על המדרכה!',
  'החלות כמעט עפו!',
  'יאללה, בזהירות!',
  'שכויח, תן לעבור!',
  'סליחה, איפה האש?',
];

export const WARDEN_LINES = [
  'אדוני! הזז את המאזדה!',
  'כאן אדום-לבן, בבקשה!',
  'לא בתחנת אוטובוס!',
  'שכויח, הורד מהירות!',
  'לפנות את מעבר החצייה!',
  'חמש דקות זה לא שעה!',
  'פקח עירוני: לעצור בצד!',
];

export const FRIEND_LINES = [
  'שכויח! קדימה למניין!',
  'ברוך ה׳ שהגעת!',
  'הבאתי סידור וטלית!',
  'ישר לבית המדרש!',
];

export const MODEST_DRESS_COLORS = [
  0x2c3e66, 0x733043, 0x355e4b, 0x5c426e, 0x456078, 0x82664e, 0x8c7040, 0x434c59,
];
export const HEAD_COVER_COLORS = [
  0xebe0cc, 0xa88a68, 0x52392b, 0x734e30, 0x303b58, 0x8f444c, 0x3e5e4e,
];
export const KIPPAH_COLORS = [0x2a5ca8, 0x22262e, 0xe8e4dc, 0x4f7348, 0x7a3f4a];
export const LAUNDRY_COLORS = [0xf6f3eb, 0x5b9bd5, 0xe06b65, 0xf2c94c, 0x62b582, 0xb586cc, 0x3c527a];
