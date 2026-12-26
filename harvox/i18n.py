"""Response templates: English, Spanish, Portuguese, French, Hindi, Hinglish.

Template-first by design: every spoken number comes from tool results, so the
agent can never hallucinate a price. Money and unit strings are pre-formatted
per country (currency-aware) by the agent. The optional LLM layer only
rephrases and is rejected if it introduces any number not in the tool output.
"""
from __future__ import annotations

T: dict[str, dict[str, str]] = {
 "greeting": {
  "en": "Hello! I am Harvox. Wherever you farm in the world, I tell you which market pays the most for your crop, after transport cost. Which country are you calling from?",
  "es": "¡Hola! Soy Harvox. Estés donde estés, te digo qué mercado paga más por tu cosecha, después del costo de transporte. ¿Desde qué país llamas?",
  "pt": "Olá! Eu sou a Harvox. Onde quer que você plante, eu digo qual mercado paga mais pela sua colheita, depois do custo de transporte. De qual país você está ligando?",
  "fr": "Bonjour ! Je suis Harvox. Où que vous cultiviez, je vous dis quel marché paie le plus pour votre récolte, après les frais de transport. De quel pays appelez-vous ?",
  "hi": "नमस्ते! मैं Harvox हूँ। आप दुनिया में कहीं भी खेती करते हों, मैं बताऊंगी कि आपकी फसल किस बाज़ार में भाड़ा काटकर सबसे ज़्यादा दाम देगी। आप किस देश से कॉल कर रहे हैं?",
  "hinglish": "Namaste! Main Harvox hoon. Aap duniya mein kahin bhi kheti karte hon, main bataungi ki aapki fasal kis market mein bhada kaatkar sabse zyada daam degi. Aap kis desh se call kar rahe hain?"
 },
 "ask_country_again": {
  "en": "Sorry, I did not catch the country. We currently cover Kenya, Brazil, India, the United States, Nigeria, Indonesia, Mexico and the Philippines. Which one are you in?",
  "es": "Perdón, no entendí el país. Por ahora cubrimos Kenia, Brasil, India, Estados Unidos, Nigeria, Indonesia, México y Filipinas. ¿En cuál estás?",
  "pt": "Desculpe, não entendi o país. Por enquanto cobrimos Quênia, Brasil, Índia, Estados Unidos, Nigéria, Indonésia, México e Filipinas. Em qual você está?",
  "fr": "Pardon, je n'ai pas compris le pays. Nous couvrons le Kenya, le Brésil, l'Inde, les États-Unis, le Nigeria, l'Indonésie, le Mexique et les Philippines. Lequel est le vôtre ?",
  "hi": "माफ़ कीजिए, देश समझ नहीं आया। अभी हम केन्या, ब्राज़ील, भारत, अमेरिका, नाइजीरिया, इंडोनेशिया, मेक्सिको और फ़िलीपींस में सेवा देते हैं। आप किस देश में हैं?",
  "hinglish": "Maaf kijiye, desh samajh nahi aaya. Abhi hum Kenya, Brazil, India, America, Nigeria, Indonesia, Mexico aur Philippines mein hain. Aap kis desh mein hain?"
 },
 "confirm_country": {
  "en": "You said {country}, is that correct? Please say yes or no.",
  "es": "Dijiste {country}, ¿correcto? Di sí o no.",
  "pt": "Você disse {country}, correto? Diga sim ou não.",
  "fr": "Vous avez dit {country}, c'est correct ? Dites oui ou non.",
  "hi": "आपने {country} कहा, सही है? हां या नहीं बोलिए।",
  "hinglish": "Aapne {country} kaha, sahi hai? Haan ya nahi boliye."
 },
 "ask_crop": {
  "en": "{country}, noted. Which crop do you want to sell?",
  "es": "{country}, anotado. ¿Qué cosecha quieres vender?",
  "pt": "{country}, anotado. Qual colheita você quer vender?",
  "fr": "{country}, noté. Quelle récolte voulez-vous vendre ?",
  "hi": "{country}, ठीक है। आप कौन सी फसल बेचना चाहते हैं?",
  "hinglish": "{country}, theek hai. Aap kaun si fasal bechna chahte hain?"
 },
 "ask_crop_again": {
  "en": "Sorry, I did not catch the crop. Please say it again — for example {examples}.",
  "es": "Perdón, no entendí la cosecha. Repítela, por ejemplo {examples}.",
  "pt": "Desculpe, não entendi a colheita. Repita, por exemplo {examples}.",
  "fr": "Pardon, je n'ai pas compris la récolte. Répétez, par exemple {examples}.",
  "hi": "माफ़ कीजिए, फसल समझ नहीं आई। फिर से बोलिए — जैसे {examples}।",
  "hinglish": "Maaf kijiye, fasal samajh nahi aayi. Phir se boliye — jaise {examples}."
 },
 "confirm_crop": {
  "en": "You said {crop}, is that correct? Please say yes or no.",
  "es": "Dijiste {crop}, ¿correcto? Di sí o no.",
  "pt": "Você disse {crop}, correto? Diga sim ou não.",
  "fr": "Vous avez dit {crop}, c'est correct ? Dites oui ou non.",
  "hi": "आपने {crop} कहा, सही है? हां या नहीं बोलिए।",
  "hinglish": "Aapne {crop} kaha, sahi hai? Haan ya nahi boliye."
 },
 "ask_region": {
  "en": "{crop}, noted. Which region or town are you near — where is your nearest market?",
  "es": "{crop}, anotado. ¿Cerca de qué región o pueblo estás? ¿Cuál es tu mercado más cercano?",
  "pt": "{crop}, anotado. Perto de qual região ou cidade você está? Qual é o seu mercado mais próximo?",
  "fr": "{crop}, noté. Près de quelle région ou ville êtes-vous ? Quel est votre marché le plus proche ?",
  "hi": "{crop}, ठीक है। आप किस इलाक़े के पास हैं? आपकी सबसे नज़दीकी मंडी कौन सी है?",
  "hinglish": "{crop}, theek hai. Aap kis ilaake ke paas hain? Aapki sabse nazdeeki mandi kaun si hai?"
 },
 "ask_region_again": {
  "en": "I did not catch the region. Please say your nearest market town again — for example {examples}.",
  "es": "No entendí la región. Repite tu mercado más cercano, por ejemplo {examples}.",
  "pt": "Não entendi a região. Repita seu mercado mais próximo, por exemplo {examples}.",
  "fr": "Je n'ai pas compris la région. Répétez votre marché le plus proche, par exemple {examples}.",
  "hi": "इलाक़ा समझ नहीं आया। अपनी नज़दीकी मंडी फिर से बोलिए — जैसे {examples}।",
  "hinglish": "Ilaaka samajh nahi aaya. Apni nazdeeki mandi phir se boliye — jaise {examples}."
 },
 "confirm_region": {
  "en": "You are near {region}, correct? Please say yes or no.",
  "es": "Estás cerca de {region}, ¿correcto? Di sí o no.",
  "pt": "Você está perto de {region}, correto? Diga sim ou não.",
  "fr": "Vous êtes près de {region}, correct ? Dites oui ou non.",
  "hi": "आप {region} के पास हैं, सही है? हां या नहीं बोलिए।",
  "hinglish": "Aap {region} ke paas hain, sahi hai? Haan ya nahi boliye."
 },
 "no_prices": {
  "en": "Sorry, prices for {crop} are not available right now. Please call again tomorrow.",
  "es": "Perdón, los precios de {crop} no están disponibles ahora. Llama mañana.",
  "pt": "Desculpe, os preços de {crop} não estão disponíveis agora. Ligue amanhã.",
  "fr": "Pardon, les prix de {crop} ne sont pas disponibles. Rappelez demain.",
  "hi": "माफ़ कीजिए, {crop} के भाव अभी उपलब्ध नहीं हैं। कृपया कल फिर कॉल कीजिए।",
  "hinglish": "Maaf kijiye, {crop} ke bhav abhi uplabdh nahi hain. Kripya kal phir call kijiye."
 },
 "result_best": {
  "en": "The best deal for {crop} is {market}. The price is {price} per {unit}. It is about {distance} kilometres from you, transport about {transport} per {unit}. After transport, you earn about {net} per {unit}.",
  "es": "La mejor opción para {crop} es {market}. El precio es {price} por {unit}. Está a unos {distance} kilómetros, el transporte cuesta unos {transport} por {unit}. Después del transporte, ganas unos {net} por {unit}.",
  "pt": "A melhor opção para {crop} é {market}. O preço é {price} por {unit}. Fica a cerca de {distance} quilômetros, o transporte custa cerca de {transport} por {unit}. Depois do transporte, você ganha cerca de {net} por {unit}.",
  "fr": "La meilleure option pour {crop} est {market}. Le prix est de {price} par {unit}. C'est à environ {distance} kilomètres, le transport coûte environ {transport} par {unit}. Après transport, vous gagnez environ {net} par {unit}.",
  "hi": "{crop} का सबसे अच्छा सौदा {market} में है। भाव {price} प्रति {unit} है। दूरी करीब {distance} किलोमीटर है, भाड़ा करीब {transport} प्रति {unit} लगेगा। भाड़ा काटकर आपको करीब {net} प्रति {unit} मिलेंगे।",
  "hinglish": "{crop} ka sabse achha sauda {market} mein hai. Bhav {price} prati {unit} hai. Doori kareeb {distance} kilometer hai, bhada kareeb {transport} prati {unit} lagega. Bhada kaatkar aapko kareeb {net} prati {unit} milenge."
 },
 "result_home_compare": {
  "en": "Your nearest market, {home_market}, pays {home_price}, which is {home_net} after transport. Going to {market} earns you {gain} more per {unit}.",
  "es": "Tu mercado más cercano, {home_market}, paga {home_price}, que es {home_net} después del transporte. Ir a {market} te da {gain} más por {unit}.",
  "pt": "Seu mercado mais próximo, {home_market}, paga {home_price}, que é {home_net} depois do transporte. Ir a {market} rende {gain} a mais por {unit}.",
  "fr": "Votre marché le plus proche, {home_market}, paie {home_price}, soit {home_net} après transport. Aller à {market} vous rapporte {gain} de plus par {unit}.",
  "hi": "आपकी नज़दीकी मंडी {home_market} में भाव {home_price} है, भाड़ा काटकर {home_net} मिलेंगे। {market} जाने से प्रति {unit} {gain} ज़्यादा मिलेंगे।",
  "hinglish": "Aapki nazdeeki mandi {home_market} mein bhav {home_price} hai, bhada kaatkar {home_net} milenge. {market} jaane se prati {unit} {gain} zyada milenge."
 },
 "result_home_best": {
  "en": "Your own market, {home_market}, is the best option. The price is {home_price} per {unit}, about {home_net} after transport. Travelling further is not worth it.",
  "es": "Tu propio mercado, {home_market}, es la mejor opción. El precio es {home_price} por {unit}, unos {home_net} después del transporte. Viajar más lejos no vale la pena.",
  "pt": "Seu próprio mercado, {home_market}, é a melhor opção. O preço é {home_price} por {unit}, cerca de {home_net} depois do transporte. Viajar mais longe não vale a pena.",
  "fr": "Votre propre marché, {home_market}, est la meilleure option. Le prix est de {home_price} par {unit}, environ {home_net} après transport. Aller plus loin ne vaut pas le coup.",
  "hi": "आपकी अपनी मंडी {home_market} ही सबसे अच्छी है। भाव {home_price} प्रति {unit} है, भाड़ा काटकर करीब {home_net} मिलेंगे। दूर जाने का फ़ायदा नहीं है।",
  "hinglish": "Aapki apni mandi {home_market} hi sabse achhi hai. Bhav {home_price} prati {unit} hai, bhada kaatkar kareeb {home_net} milenge. Door jaane ka fayda nahi hai."
 },
 "advice_sell_soon_rain": {
  "en": "Rain is expected tomorrow and this crop spoils quickly, so selling tomorrow itself is wise.",
  "es": "Mañana se espera lluvia y esta cosecha se echa a perder rápido, así que conviene vender mañana mismo.",
  "pt": "Amanhã deve chover e esta colheita estraga rápido, então vale vender amanhã mesmo.",
  "fr": "La pluie est attendue demain et cette récolte s'abîme vite, donc vendez dès demain.",
  "hi": "कल बारिश की संभावना है और यह फसल जल्दी खराब होती है, इसलिए कल ही बेच देना ठीक रहेगा।",
  "hinglish": "Kal baarish ki sambhavna hai aur yeh fasal jaldi kharab hoti hai, isliye kal hi bech dena theek rahega."
 },
 "advice_trend_rising": {
  "en": "Prices have been rising over the last seven days. If you can store the crop, waiting a few days may pay off.",
  "es": "Los precios han subido en los últimos siete días. Si puedes almacenar la cosecha, esperar unos días puede convenir.",
  "pt": "Os preços subiram nos últimos sete dias. Se você pode armazenar a colheita, esperar alguns dias pode compensar.",
  "fr": "Les prix ont augmenté ces sept derniers jours. Si vous pouvez stocker la récolte, attendre quelques jours peut payer.",
  "hi": "पिछले सात दिनों में भाव बढ़ रहे हैं। अगर भंडारण की सुविधा है, तो कुछ दिन रुकने से फ़ायदा हो सकता है।",
  "hinglish": "Pichhle saat dinon mein bhav badh rahe hain. Agar bhandaran ki suvidha hai, to kuchh din rukne se fayda ho sakta hai."
 },
 "advice_trend_falling": {
  "en": "Prices have been falling over the last seven days, so do not wait too long.",
  "es": "Los precios han bajado en los últimos siete días, así que no esperes demasiado.",
  "pt": "Os preços caíram nos últimos sete dias, então não espere muito.",
  "fr": "Les prix ont baissé ces sept derniers jours, donc n'attendez pas trop longtemps.",
  "hi": "पिछले सात दिनों में भाव गिर रहे हैं, इसलिए ज़्यादा इंतज़ार न करें।",
  "hinglish": "Pichhle saat dinon mein bhav gir rahe hain, isliye zyada intezaar na karein."
 },
 "weather_line": {
  "en": "Tomorrow's weather near you: maximum temperature about {temp} degrees, rain {rain} millimetres.",
  "es": "El clima de mañana cerca de ti: temperatura máxima de unos {temp} grados, lluvia de {rain} milímetros.",
  "pt": "O tempo de amanhã perto de você: temperatura máxima de cerca de {temp} graus, chuva de {rain} milímetros.",
  "fr": "La météo de demain près de chez vous : température maximale d'environ {temp} degrés, pluie de {rain} millimètres.",
  "hi": "कल का मौसम: अधिकतम तापमान करीब {temp} डिग्री, बारिश {rain} मिलीमीटर।",
  "hinglish": "Kal ka mausam: adhiktam taapmaan kareeb {temp} degree, baarish {rain} millimeter."
 },
 "sample_note": {
  "en": "Please note, these are sample prices for demonstration. Live market data connects country by country.",
  "es": "Ten en cuenta que son precios de muestra para demostración. Los datos en vivo se conectan país por país.",
  "pt": "Observe que são preços de amostra para demonstração. Os dados ao vivo são conectados país por país.",
  "fr": "Notez que ce sont des prix d'exemple pour la démonstration. Les données en direct sont connectées pays par pays.",
  "hi": "ध्यान दें, ये नमूना भाव हैं, प्रदर्शन के लिए। असली भाव देश-दर-देश जुड़ रहे हैं।",
  "hinglish": "Dhyaan dein, ye namuna bhav hain, pradarshan ke liye. Asli bhav desh-dar-desh jud rahe hain."
 },
 "source_note": {
  "en": "Prices are as of {date}, source {source}.",
  "es": "Precios al {date}, fuente {source}.",
  "pt": "Preços de {date}, fonte {source}.",
  "fr": "Prix au {date}, source {source}.",
  "hi": "भाव {date} के हैं, स्रोत {source}।",
  "hinglish": "Bhav {date} ke hain, strot {source}."
 },
 "sms_sent": {
  "en": "I have sent the price details to your phone by SMS.",
  "es": "Te envié los precios por SMS a tu teléfono.",
  "pt": "Enviei os preços por SMS para o seu telefone.",
  "fr": "Je vous ai envoyé les prix par SMS.",
  "hi": "मैंने आपके फोन पर भाव की जानकारी SMS से भेज दी है।",
  "hinglish": "Maine aapke phone par bhav ki jaankari SMS se bhej di hai."
 },
 "ask_another": {
  "en": "Would you like prices for another crop?",
  "es": "¿Quieres precios de otra cosecha?",
  "pt": "Quer preços de outra colheita?",
  "fr": "Voulez-vous les prix d'une autre récolte ?",
  "hi": "क्या आप किसी और फसल का भाव जानना चाहते हैं?",
  "hinglish": "Kya aap kisi aur fasal ka bhav jaanna chahte hain?"
 },
 "goodbye": {
  "en": "Thank you for calling Harvox. Wishing you a great price for your harvest, wherever you farm!",
  "es": "Gracias por llamar a Harvox. ¡Que consigas un gran precio por tu cosecha!",
  "pt": "Obrigado por ligar para a Harvox. Que você consiga um ótimo preço pela sua colheita!",
  "fr": "Merci d'avoir appelé Harvox. Nous vous souhaitons un excellent prix pour votre récolte !",
  "hi": "धन्यवाद! Harvox को कॉल करने के लिए शुक्रिया। आपकी फसल का अच्छा दाम मिले, यही शुभकामना है।",
  "hinglish": "Dhanyavaad! Harvox ko call karne ke liye shukriya. Aapki fasal ka achha daam mile, yahi shubhkamna hai."
 },
 "dtmf_hint": {
  "en": "You can also use the keypad for common crops: press 1 for maize, 2 for rice, 3 for wheat, 4 for soybean.",
  "es": "También puedes usar el teclado: pulsa 1 para maíz, 2 para arroz, 3 para trigo, 4 para soja.",
  "pt": "Você também pode usar o teclado: aperte 1 para milho, 2 para arroz, 3 para trigo, 4 para soja.",
  "fr": "Vous pouvez aussi utiliser le clavier : 1 pour le maïs, 2 pour le riz, 3 pour le blé, 4 pour le soja.",
  "hi": "आप कीपैड से भी चुन सकते हैं: मक्का के लिए 1, धान के लिए 2, गेहूं के लिए 3, सोयाबीन के लिए 4 दबाइए।",
  "hinglish": "Aap keypad se bhi chun sakte hain: makka ke liye 1, dhaan ke liye 2, gehun ke liye 3, soybean ke liye 4 dabaiye."
 }
}

# DTMF keypad fallback for globally common crops.
DTMF_CROPS = {"1": "maize", "2": "rice", "3": "wheat", "4": "soybean",
              "5": "coffee", "6": "beans", "7": "onion", "8": "banana"}

LANGUAGES = ["en", "es", "pt", "fr", "hi", "hinglish"]


def say(key: str, lang: str, **fields) -> str:
    template = T[key].get(lang) or T[key]["en"]
    return template.format(**fields)
