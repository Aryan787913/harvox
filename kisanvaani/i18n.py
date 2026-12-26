"""Response templates in Hindi (Devanagari), Hinglish (Roman Hindi) and English.

Template-first by design: every spoken number comes from tool results, so the
agent can never hallucinate a price. The optional LLM layer only rephrases
and is rejected if it introduces any number not in the tool output (llm.py).
"""
from __future__ import annotations

T: dict[str, dict[str, str]] = {
    "greeting": {
        "hi": "नमस्ते! मैं किसानवाणी हूँ। मैं आपको बताऊंगी कि आपकी फसल किस मंडी में बेचने पर सबसे ज़्यादा पैसा मिलेगा। आप कौन सी फसल बेचना चाहते हैं?",
        "hinglish": "Namaste! Main KisanVaani hoon. Main aapko bataungi ki aapki fasal kis mandi mein bechne par sabse zyada paisa milega. Aap kaun si fasal bechna chahte hain?",
        "en": "Namaste! I am KisanVaani. I will tell you which market pays you the most for your crop, after transport cost. Which crop do you want to sell?",
    },
    "ask_crop_again": {
        "hi": "माफ़ कीजिए, फसल का नाम समझ नहीं आया। कृपया फिर से बोलिए — जैसे प्याज़, टमाटर, गेहूं या सोयाबीन।",
        "hinglish": "Maaf kijiye, fasal ka naam samajh nahi aaya. Phir se boliye — jaise pyaaz, tamatar, gehun ya soybean.",
        "en": "Sorry, I did not catch the crop name. Please say it again — for example onion, tomato, wheat or soybean.",
    },
    "confirm_crop": {
        "hi": "आपने {crop} कहा, सही है? हां या नहीं बोलिए।",
        "hinglish": "Aapne {crop} kaha, sahi hai? Haan ya nahi boliye.",
        "en": "You said {crop}, is that correct? Please say yes or no.",
    },
    "ask_district": {
        "hi": "{crop}, ठीक है। अब बताइए, आप किस ज़िले से हैं? आपकी सबसे नज़दीकी मंडी कौन सी है?",
        "hinglish": "{crop}, theek hai. Ab bataiye, aap kis zile se hain? Aapki sabse nazdeeki mandi kaun si hai?",
        "en": "{crop}, noted. Now tell me your district — which is your nearest market town?",
    },
    "ask_district_again": {
        "hi": "ज़िले का नाम समझ नहीं आया। कृपया फिर से बोलिए — जैसे नाशिक, पुणे, नागपुर या इंदौर।",
        "hinglish": "Zile ka naam samajh nahi aaya. Phir se boliye — jaise Nashik, Pune, Nagpur ya Indore.",
        "en": "I did not catch the district. Please say it again — for example Nashik, Pune, Nagpur or Indore.",
    },
    "confirm_district": {
        "hi": "आप {district} से हैं, सही है? हां या नहीं बोलिए।",
        "hinglish": "Aap {district} se hain, sahi hai? Haan ya nahi boliye.",
        "en": "You are from {district}, correct? Please say yes or no.",
    },
    "no_prices": {
        "hi": "माफ़ कीजिए, {crop} के भाव अभी उपलब्ध नहीं हैं। कृपया कल फिर कॉल कीजिए।",
        "hinglish": "Maaf kijiye, {crop} ke bhav abhi uplabdh nahi hain. Kripya kal phir call kijiye.",
        "en": "Sorry, prices for {crop} are not available right now. Please call again tomorrow.",
    },
    "result_best": {
        "hi": "{crop} का सबसे अच्छा सौदा {market} मंडी में है। भाव {price} रुपये प्रति क्विंटल है। आपके यहां से दूरी करीब {distance} किलोमीटर है, भाड़ा करीब {transport} रुपये प्रति क्विंटल लगेगा। भाड़ा काटकर आपको करीब {net} रुपये प्रति क्विंटल मिलेंगे।",
        "hinglish": "{crop} ka sabse achha sauda {market} mandi mein hai. Bhav {price} rupaye prati quintal hai. Aapke yahan se doori kareeb {distance} kilometer hai, bhada kareeb {transport} rupaye prati quintal lagega. Bhada kaatkar aapko kareeb {net} rupaye prati quintal milenge.",
        "en": "The best deal for {crop} is {market} market. The price is {price} rupees per quintal. It is about {distance} kilometres from you, transport will cost about {transport} rupees per quintal. After transport, you earn about {net} rupees per quintal.",
    },
    "result_home_compare": {
        "hi": "आपकी नज़दीकी मंडी {home_market} में भाव {home_price} रुपये है, भाड़ा काटकर {home_net} रुपये मिलेंगे। {market} जाने से प्रति क्विंटल {gain} रुपये ज़्यादा मिलेंगे।",
        "hinglish": "Aapki nazdeeki mandi {home_market} mein bhav {home_price} rupaye hai, bhada kaatkar {home_net} rupaye milenge. {market} jaane se prati quintal {gain} rupaye zyada milenge.",
        "en": "Your nearest market, {home_market}, pays {home_price} rupees, which is {home_net} rupees after transport. Going to {market} earns you {gain} rupees more per quintal.",
    },
    "result_home_best": {
        "hi": "आपकी अपनी मंडी {home_market} ही सबसे अच्छी है। भाव {home_price} रुपये प्रति क्विंटल है, भाड़ा काटकर करीब {home_net} रुपये मिलेंगे। दूर जाने का फ़ायदा नहीं है।",
        "hinglish": "Aapki apni mandi {home_market} hi sabse achhi hai. Bhav {home_price} rupaye prati quintal hai, bhada kaatkar kareeb {home_net} rupaye milenge. Door jaane ka fayda nahi hai.",
        "en": "Your own market, {home_market}, is the best option. The price is {home_price} rupees per quintal, about {home_net} rupees after transport. Travelling further is not worth it.",
    },
    "advice_sell_soon_rain": {
        "hi": "कल बारिश की संभावना है और यह फसल जल्दी खराब होती है, इसलिए कल ही बेच देना ठीक रहेगा।",
        "hinglish": "Kal baarish ki sambhavna hai aur yeh fasal jaldi kharab hoti hai, isliye kal hi bech dena theek rahega.",
        "en": "Rain is expected tomorrow and this crop spoils quickly, so selling tomorrow itself is wise.",
    },
    "advice_trend_rising": {
        "hi": "पिछले सात दिनों में भाव बढ़ रहे हैं। अगर भंडारण की सुविधा है, तो कुछ दिन रुकने से फ़ायदा हो सकता है।",
        "hinglish": "Pichhle saat dinon mein bhav badh rahe hain. Agar bhandaran ki suvidha hai, to kuchh din rukne se fayda ho sakta hai.",
        "en": "Prices have been rising over the last seven days. If you can store the crop, waiting a few days may pay off.",
    },
    "advice_trend_falling": {
        "hi": "पिछले सात दिनों में भाव गिर रहे हैं, इसलिए ज़्यादा इंतज़ार न करें।",
        "hinglish": "Pichhle saat dinon mein bhav gir rahe hain, isliye zyada intezaar na karein.",
        "en": "Prices have been falling over the last seven days, so do not wait too long.",
    },
    "weather_line": {
        "hi": "कल का मौसम: अधिकतम तापमान करीब {temp} डिग्री, बारिश {rain} मिलीमीटर।",
        "hinglish": "Kal ka mausam: adhiktam taapmaan kareeb {temp} degree, baarish {rain} millimeter.",
        "en": "Tomorrow's weather: maximum temperature about {temp} degrees, rain {rain} millimetres.",
    },
    "sample_note": {
        "hi": "ध्यान दें, ये नमूना भाव हैं, प्रदर्शन के लिए। असली भाव के लिए जल्द ही लाइव डेटा जुड़ेगा।",
        "hinglish": "Dhyaan dein, ye namuna bhav hain, pradarshan ke liye. Asli bhav ke liye jald hi live data judega.",
        "en": "Please note, these are sample prices for demonstration. Live data will be connected soon.",
    },
    "source_note": {
        "hi": "भाव {date} के हैं, स्रोत {source}।",
        "hinglish": "Bhav {date} ke hain, strot {source}.",
        "en": "Prices are as of {date}, source {source}.",
    },
    "sms_sent": {
        "hi": "मैंने आपके फोन पर भाव की जानकारी SMS से भेज दी है।",
        "hinglish": "Maine aapke phone par bhav ki jaankari SMS se bhej di hai.",
        "en": "I have sent the price details to your phone by SMS.",
    },
    "ask_another": {
        "hi": "क्या आप किसी और फसल का भाव जानना चाहते हैं?",
        "hinglish": "Kya aap kisi aur fasal ka bhav jaanna chahte hain?",
        "en": "Would you like prices for another crop?",
    },
    "goodbye": {
        "hi": "धन्यवाद! किसानवाणी को कॉल करने के लिए शुक्रिया। आपकी फसल का अच्छा दाम मिले, यही शुभकामना है।",
        "hinglish": "Dhanyavaad! KisanVaani ko call karne ke liye shukriya. Aapki fasal ka achha daam mile, yahi shubhkamna hai.",
        "en": "Thank you for calling KisanVaani. Wishing you a great price for your harvest!",
    },
    "dtmf_hint": {
        "hi": "आप कीपैड से भी चुन सकते हैं: प्याज़ के लिए 1, टमाटर के लिए 2, गेहूं के लिए 3, सोयाबीन के लिए 4 दबाइए।",
        "hinglish": "Aap keypad se bhi chun sakte hain: pyaaz ke liye 1, tamatar ke liye 2, gehun ke liye 3, soybean ke liye 4 dabaiye.",
        "en": "You can also use the keypad: press 1 for onion, 2 for tomato, 3 for wheat, 4 for soybean.",
    },
}

# DTMF keypad fallback: crop selection when speech fails twice.
DTMF_CROPS = {"1": "onion", "2": "tomato", "3": "wheat", "4": "soybean",
              "5": "potato", "6": "cotton", "7": "maize", "8": "banana"}


def say(key: str, lang: str, **fields) -> str:
    template = T[key].get(lang) or T[key]["en"]
    return template.format(**fields)
