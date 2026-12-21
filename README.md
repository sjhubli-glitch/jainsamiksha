# जैन समीक्षा — Jain Samiksha

जैन धर्म की पुस्तकें — ऑनलाइन पढ़ें और मुफ़्त डाउनलोड करें।

वेबसाइट: https://jainsamiksha.pages.dev

नई पुस्तक जोड़ने के लिए: PDF और cover (.jpg) upload करें, फिर `books.js` में उसका विवरण जोड़ें।

## नया रूप (पन्ने पलटने वाली किताब, 📝 पाठ, 🔊 सुनें, 💬 प्रतिक्रिया, इंस्टॉल)
- `viewer.html?b=<slug>` किताब खोलता है। किताब के पन्ने `books/<slug>/pages/`, पाठ `books/<slug>/pages.json`, सूचना `books.json` में।
- `books.js` में किताब के विवरण में `slug: "..."` भी लिखें, तभी "पढ़ें" बटन नए रूप में खुलेगा।
- नई किताब के लिए: `python3 tools/add_book.py --slug ... --title "..." --pdf ... [--docx ...]`, फिर books.js में विवरण जोड़ें।
