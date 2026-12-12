# HUNHAX KARAOĞLAN AI v0.3 – anime Secretary Edition

Windows için modüler masaüstü asistanı. v0.1 araçları korunmuş; v0.2 ile şeffaf, sürüklenebilir masaüstü karakter katmanı ve canlı CPU/RAM göstergesi eklenmiştir.

## Özellikler
- PySide6 masaüstü arayüzü ve sistem tepsisi
- Yazılı komut ve 5 saniyelik ses kaydıyla konuşma
- Gemini kullanıcıyla konuşur ve ses üretir; Groq yalnızca arka planda araç/işlem planlar. Her iki API anahtarı gerekir.
- Mevcut Windows uygulama, sistem, ağ ve cihaz araçları
- Onay gerektiren işlemler ve sesli parola doğrulaması
- Yeni: animasyonlu 2D masaüstü karakteri; dinliyor/düşünüyor/konuşuyor durumları
- Yeni: karakter üzerinde canlı CPU/RAM göstergesi; karakter sürüklenebilir ve gizlenebilir

> Not: v0.2 karakteri şeffaf bir masaüstü penceresidir; Windows'un gerçek duvar kâğıdını değiştirmez. Gerçek video/animasyon wallpaper entegrasyonu sonraki sürüm için ayrı bir özelliktir. Ağız animasyonu konuşma durumunu görsel olarak temsil eder; dudak senkronizasyonu değildir.

## Kurulum
Python 3.10+ önerilir. Proje klasöründe:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m karaoglan.app
```

Arayüzde **🤖 Masaüstü karakteri** düğmesine basarak karakteri göster/gizle. Karakteri fareyle sürükleyebilirsin.

## API anahtarı
Gemini veya Groq anahtarını işletim sisteminin güvenli anahtar deposuna kaydetmek için:

```powershell
python -c "from karaoglan.config import set_secret; set_secret('gemini','API_ANAHTARIN')"
```

Groq için anahtar adı `groq` olur.

## Testler

```powershell
pytest -q
```

v0.1 test paketi korunmuştur. GUI ve mikrofon özelliklerini gerçek Windows ortamında ayrıca denemek gerekir.


## v0.2.2 tanılama düzeltmesi
- API HTTP hatalarında sağlayıcının döndürdüğü açıklama artık gösterilir (ör. Groq 403 izin/model engeli).
- Uzun yanıtlar için HTTP zaman aşımı 30 saniyeden 90 saniyeye çıkarılmıştır.


## v0.2.3 – Hata tanılama
Bu sürümde iki sağlayıcı da başarısız olduğunda asistan genel mesajın altında sağlayıcı bazlı hata ayrıntısını gösterir. API anahtarları hata mesajına eklenmez.

Güncelleme: ZIP'i yeni bir klasöre çıkarın, o klasörde `python -m pip install -r requirements.txt` çalıştırın ve `python -m karaoglan.app` ile başlatın. Eski klasördeki `karaoglan` paketini çalıştırmadığınızdan emin olun.


## v0.3 –  Sekreter Modu
- Masaüstü karakteri, siyah takım elbiseli anime sekreter portresiyle yenilendi.
- Karakter penceresi büyütüldü; sürüklenebilir ve şeffaf masaüstü katmanı olarak çalışır.
- Durumlar: hazır, dinliyor, düşünüyor, konuşuyor. Konuşma animasyonu görsel temsildir; gerçek dudak senkronizasyonu değildir.
- Ana pencereye pembe/mor HUNHAX teması eklendi.
- Gemini istek zaman aşımı 120 saniyeye çıkarıldı.
- Groq HTTP 403 / Cloudflare 1010 hatası, API anahtarı hatasından ayrı açıklanır. 1010 engelini istemci kodu tek başına aşamaz; farklı ağda deneme veya Groq desteğine başvurma gerekebilir.

## Güncelleme
ZIP'i yeni bir klasöre çıkarın. Önceki sürüm klasörünün üzerine yazmayın. Ardından:

```powershell
python -m pip install -r requirements.txt
python -m karaoglan.app
```

Masaüstü karakterini **👩‍💼  karakteri** düğmesiyle açıp kapatabilirsiniz.


## v0.3.1 – Türkçe ses düzeltmesi
- Windows TTS artık varsayılan sesi kullanmak yerine `tr-TR` kültüründeki yüklü sesi seçer.
- Türkçe Windows konuşma sesi yoksa arayüzde açık kurulum yönergesi gösterir.
- İsteğe bağlı Piper Türkçe modeli `KARAOGLAN_PIPER_MODEL` ile kullanılabilir; Piper başarısız olursa Windows Türkçe sesi denenir.
- Konuşma başarısızlığı artık sessizce yutulmaz; arayüzde hata nedeni gösterilir.

Windows'ta Türkçe konuşma sesi için: Ayarlar → Saat ve Dil → Dil ve Bölge → Türkçe → Dil seçenekleri → Konuşma paketini yükleyin. Ardından uygulamayı kapatıp yeniden açın.


## v0.3.2 – Daha hızlı yanıt ve Türkçe ses
- Varsayılan API okuma zaman aşımı 120 saniyeden 25 saniyeye indirildi.
- Türkçe ses için `edge-tts` + `pygame` eklendi. Varsayılan ses `tr-TR-EmelNeural`; `KARAOGLAN_TTS_VOICE=tr-TR-AhmetNeural` ile erkek ses seçilebilir.
- Edge TTS internet gerektirir ve API anahtarı istemez. Erişilemezse yapılandırılmış Piper, ardından Windows SAPI Türkçe sesi denenir.
- Groq HTTP 403 / Cloudflare 1010 istemci kodundan kesin olarak kaldırılamaz; farklı ağ veya Groq desteği gerekir. Gemini 25 saniyede yanıt vermezse tanılama gösterilir.

Güncelleme: ZIP'i yeni klasöre çıkarın, `python -m pip install -r requirements.txt` çalıştırın ve `python -m karaoglan.app` ile başlatın.

## v0.3.3 – PIN korumalı Gizli Mod
- Ayarlar menüsüne **Gizli Modu Aç** eklendi (`Ctrl+Shift+P`). İlk kullanımda en az 4 karakterli PIN belirlenir; sonraki girişlerde PIN doğrulanır.
- PIN düz metin saklanmaz; rastgele salt ve PBKDF2-HMAC-SHA256 özeti `%APPDATA%\HUNHAX\KaraoglanAI\private_mode.json` içinde tutulur.
- Gizli oturum, normal sohbet geçmişinden ayrılır. Gizli Mod kilitlenince avatar gizlenir, ekrandaki sohbet temizlenir ve asistanın geçici geçmişi bellekten silinir.
- `Escape` Gizli Modu kilitler. `Ctrl+Shift+H` ana pencereyi ve avatarı hızlıca gizler/gösterir.
- Bu özellik yerel uygulama arayüzüne PIN kilidi sağlar; Windows hesabının dosyalarını şifrelemez. Bulut sağlayıcısı (Gemini/Groq) kullanılırken mesajlar ilgili sağlayıcıya gönderilir. Gizlilik için bulut bağlantısı kapatılmalı veya yerel model kullanılmalıdır.

Kurulum ve başlatma önceki sürümle aynıdır:

```powershell
python -m pip install -r requirements.txt
python -m karaoglan.app
```

## v0.3.4 – Gemini 3.1 Flash Live
- Ayrı bir **Gemini Live** ses oturumu eklendi; model kimliği `gemini-3.1-flash-live-preview` olarak ayarlandı.
- Ana arayüzde **Gemini Live Başlat/Durdur** düğmesi bulunur. Oturumda mikrofon sesi 16 kHz PCM olarak akıtılır, modelin 24 kHz PCM yanıtı hoparlörden çalınır.
- Türkçe konuşma talimatı ve giriş/çıkış transkripsiyonları etkinleştirilir.
- Live API, eski `generateContent` sohbet sağlayıcısından ayrı bir WebSocket oturumudur. Bu nedenle normal yazılı sohbet modeli `gemini` ayarı olarak kalır; Live model `gemini_live` ayarıdır.
- Live API için aynı Gemini API anahtarı kullanılır. Groq anahtarı Live ses oturumu için gerekli değildir.
- Canlı ses için `google-genai` ve `sounddevice` bağımlılıkları eklendi.

Başlatmak için `requirements.txt` dosyasını güncelleyin, uygulamayı açın ve **🔴 Gemini Live Başlat** düğmesine basın. İlk bağlantıda mikrofon erişimine izin verin. Durdurmak için aynı düğmeye tekrar basın. Bu mod sürekli mikrofon akışı kullanır; açık olduğunu arayüzdeki düğmeden takip edin.

Model: `gemini-3.1-flash-live-preview` (Gemini Developer API / Live API). Live model kimliğini `settings.json` içindeki `models.gemini_live` alanından değiştirebilirsiniz.

## v0.3.6 – Edition deposu ve yerel hafıza
- Bu sürüm `Karao-lan-AI-Edition` deposu için v0.3.5 kaynaklarından oluşturulmuştur; mevcut PySide6 arayüzü, Boa Hancock karakteri, Gemini Live, PIN korumalı Gizli Mod ve Windows araçları korunur.
- Yerel SQLite hafızası eklendi. `Bunu hatırla: ...`, `Bunu unut: ...` ve `Hafızamı göster` komutları kullanılabilir. Bilgiler cihazda `~/.karaoglan/memory.sqlite3` içinde saklanır.
- Gizli Mod açıkken kalıcı hafıza okuma/yazma kapatılır.
- Gemini/Groq normal sohbet HTTP isteklerinde geçici HTTP 503 yoğunluk hataları için kısa otomatik tekrar denemesi eklendi. 403 / Cloudflare 1010 engelini aşmaya çalışmaz.

Not: Hafızadaki bilgiler normal modda yanıt bağlamına eklenir ve bulut sağlayıcısına gönderilebilir. Hassas bilgi kaydetmeyin. Gemini Live ses oturumu ayrı bir bağlantıdır; bu 503 tekrar denemesi Live WebSocket oturumunu kapsamıyor.


## Groq sohbet modeli

- Normal yazılı sohbet için Groq varsayılan modeli `openai/gpt-oss-20b` olarak ayarlanmıştır.
- Model, Groq Chat Completions uç noktası üzerinden çağrılır ve araç/fonksiyon çağrılarını destekler.
- Daha önce varsayılan `llama-3.3-70b-versatile` modelini kaydetmiş eski `settings.json` dosyaları otomatik olarak GPT-OSS 20B'ye yükseltilir. Kullanıcının farklı bir özel model seçimi korunur.
- Gemini Live ses oturumu ayrı çalışır; bu değişiklik Gemini Live modelini Groq'a dönüştürmez.

## Uygulama içinden otomatik güncelleme
- Ana penceredeki **⬆ Güncellemeleri denetle** düğmesi GitHub'daki `main` dalını kontrol eder.
- Yeni sürüm bulunursa onayından sonra kaynak kodu otomatik indirir, uygulama paketini günceller ve gerekli Python paketlerini kurmayı dener.
- Güncelleme sırasında uygulama kapanır ve yeni sürüm otomatik yeniden başlatılır.
- Kişisel ayarlar ve yerel hafıza `~/.karaoglan` klasöründe tutulduğu için güncellemede silinmez.
- Güncelleme kayıtları proje klasöründeki `karaoglan-update.log` dosyasına yazılır.
- Bu güncelleyici, README'deki gibi kaynak kod klasöründen `python -m karaoglan.app` komutuyla çalışan kurulum içindir; tek dosyalı/ paketlenmiş EXE dağıtımını henüz güncellemez.

## Karakterler

**Hancock**
- 25 yaş üstü yetişkin kadın karakter.
- Uzun siyah saç, mavi göz ve zarif siyah sekreter kıyafeti.
- Özgüvenli, zarif, zeki ve sıcak kişilik.
- Türkçe kadın sesi: Emel.

**Benyamin**
- 25 yaş üstü yetişkin erkek karakter.
- Takım elbiseli, olgun ve karizmatik görünüm.
- Sakin, ağırbaşlı ve güvenilir kişilik.
- Türkçe erkek sesi: Ahmet.

Karakterler arayüzdeki **Karakter** düğmesiyle değiştirilir; seçim saklanır.

## Bilgisayar uyku komutları
- Yazılı veya mikrofondan algılanan **"Karaoğlan uyu"** / **"Bilgisayarı uykuya al"** komutu, onay penceresinden sonra Windows'u uykuya alır.
- Uyku sırasında uygulama ve mikrofon komut dinleyemez. Bilgisayarı güç düğmesi veya Windows'un desteklediği klavye/fare ile uyandırın.
- Bilgisayar uyandıktan sonra uygulama çalışmaya devam ediyorsa **"Karaoğlan uyan"** komutuna yanıt verir. Bu komut donanımsal uyandırma yerine geçmez.


## v0.3.7 – Neon HUD ve karakter portreleri
- Ana pencere koyu neon HUD düzenine geçirildi; sohbet alanı, karakter portresi ve hızlı komutlar ayrı panellerde gösterilir.
- Hancock portresi korunur. Benyamin için sarı saçlı, göz bantlı, takım elbiseli özgün anime portresi eklendi.
- Masaüstü avatarı da seçilen Hancock/Benyamin portresini kullanır; seçim kalıcıdır.
- Bilgisayarı uyutma, uyanma hakkında bilgi ve güvenli optimizasyon isteği için hızlı işlem düğmeleri eklendi.
- Uyku düğmesi mevcut onay mekanizmasını kullanır. Windows uyku durumundayken uygulama mikrofonla komut alamaz; fiziksel güç düğmesi veya desteklenen klavye/fare ile uyandırılmalıdır.
- Görsel düzen ve düğmeler kaynak kodunda eklendi; gerçek Windows cihazında arayüz, SVG çizimi, ses ve uyku davranışı ayrıca test edilmelidir.


## Gemini Live ses sürekliliği iyileştirmesi
- Mikrofon gönderimi ve hoparlör oynatımı birbirinden ayrıldı; ses çalma artık asyncio/WebSocket döngüsünü bloklamaz.
- Mikrofon ve hoparlör kuyrukları sınırlıdır; gecikme birikirse en eski ses parçaları düşürülür.
- Live receive akışı tamamlanan turdan sonra yeniden dinlemeye devam eder.
- GoAway ve geçici bağlantı kopmalarında en fazla 4 kontrollü yeniden bağlanma denemesi yapılır.
- Gemini 404, 429 ve 401/403 hataları kullanıcıya ayrı açıklanır; kota hatasında sonsuz yeniden deneme yapılmaz.
- Referans alınan v0.4.3 ZIP içindeki ses modülü, HUNHAX_PC_DOKTORU_v0.4/voice_chat.py konumundaydı; yalnızca Gemini Live ses sürekliliği yaklaşımı Karaoğlan'ın PySide6 modülüne uyarlandı. ZIP'in kendisi doğrudan Karaoğlan repo kaynağı değildi.
- Gerçek mikrofon, hoparlör, uzun süreli bağlantı ve GoAway senaryoları Windows cihazında ayrıca test edilmelidir.


## v0.3.8 – Gizli Mod sohbet profili
- PIN korumalı Gizli Mod açıldığında asistanın geçici sistem talimatları etkinleşir; Hancock daha samimi, romantik ve flörtöz bir üslup kullanır.
- Yetişkin ilişkileri, cinsellik, cinsel sağlık, rıza, sınırlar, korunma ve yakınlık konuları yargılamadan; açık fakat grafik olmayan, bilgilendirici bir dille konuşulabilir.
- Açık cinsel eylem betimlemesi ve erotik rol yapma bu sohbet profilinin kapsamı dışındadır.
- Gizli Modda kalıcı hafıza okuma/yazma kapalı kalır; oturum talimatları yalnızca o anki API isteğine eklenir ve normal sohbet geçmişine kaydedilmez.
- Gizli Mod kilitlenince romantik profil devre dışı kalır. Bulut sağlayıcı kullanıldığında mesajlar seçili sağlayıcıya iletilir; yerel PIN sağlayıcı tarafında gizlilik sağlamaz.


## v0.5 – Sürekli ses ve yerel uyandırma

- Sohbet ekranındaki **🎙 Sürekli Dinle** düğmesi mikrofonu açar/kapatır. Konuşma, RMS tabanlı VAD ile algılanır; yaklaşık 1 saniyelik sessizlikte kayıt tamamlanır.
- **🔔 Uyandırma** düğmesi yerel uyandırma modunu açar. "Karaoğlan" dedikten sonra komutunu söyle. "Karaoğlan, saati aç" gibi aynı cümlede komut da verilebilir.
- Uyandırma modu, uyandırma sözcüğünü algılamak için yerel Faster-Whisper modelini kullanır; ses bu algılama aşamasında buluta gönderilmez. Bu yöntem küçük bir anahtar-kelime motorundan daha ağırdır ve i7-7700HQ işlemcide gecikme/CPU kullanımı oluşturabilir.
- Sürekli dinleme modunda transkripsiyon önce yapılandırılmış Groq servisini, başarısız olursa yerel Faster-Whisper'ı dener. Groq kullanılmasını istemiyorsanız anahtarını kaldırarak yerel yedeğe geçebilirsiniz.
- Yerel Whisper modeli ilk kullanımda yüklenir ve sonraki kayıtlarda bellekte tutulur.
- Masaüstü karakteri için dinleme/düşünme/konuşma durum animasyonları, göz kırpma ve stilize ağız hareketi eklendi. Ağız hareketi şu an yaklaşık görsel animasyondur; fonem veya gerçek ses dalga biçimiyle hassas dudak senkronizasyonu değildir.
- Mikrofonu kapatmak için aktif ses modunun düğmesine tekrar basın. Uygulama kapanırken ses döngüsü durdurma sinyali alır.

Kurulum/güncelleme:

```powershell
python -m pip install -r requirements.txt
python -m karaoglan.app
```

İlk denemede **🎙 Sürekli Dinle** ile başlayın. Mikrofon izinlerini ve giriş aygıtını kontrol edin. Uyandırma modunu ayrıca deneyin; ilk yerel model yüklemesi zaman alabilir.


## Masaüstü işlemleri ve karakter GIF'leri

- Sohbette izinli listedeki uygulamaları açmasını, ses seviyesini değiştirmesini veya ekran görüntüsü almasını isteyebilirsiniz.
- `dosya_ac` aracı dosyaları yalnızca Masaüstü, Belgeler, İndirilenler, Resimler, Müzik ve Videolar klasörlerinde açar; her açma isteğinde onay penceresi gösterilir.
- Ana penceredeki **🎭 Duygu GIF'leri** düğmesinden Hancock ve Benyamin için durum/duygu başına GIF seçebilirsiniz. Hazır, dinliyor, düşünüyor, konuşuyor, mutlu, gülüyor, üzgün, ağlıyor, utanıyor ve şaşırıyor durumları desteklenir.
- GIF'ler `~/.karaoglan/character_gifs/` klasörüne kopyalanır. Duygu GIF'i yoksa karakterin sabit portresi gösterilir. Konuşma yanıtındaki duygu ifadeleri eşleşirse ilgili GIF oynatılır.


## Eklenti ve beceri merkezi

- Ana penceredeki **🧰 Eklenti / Skill Merkezi** düğmesiyle beceri ekleyebilir, düzenleyebilir, devre dışı bırakabilir veya silebilirsiniz.
- Her beceri bir ad, virgülle ayrılmış tetikleyiciler ve talimatlardan oluşur. Tetikleyici ifade kullanıcı mesajında geçtiğinde etkin becerinin talimatı o isteğe eklenir; en fazla üç beceri uygulanır.
- Beceri dosyaları `~/.karaoglan/skills/` klasöründe JSON olarak tutulur. Windows'ta bu genellikle `%USERPROFILE%\\.karaoglan\\skills` konumudur. Uygulamadaki **Klasörü aç** düğmesi doğru konumu açar.
- Bu merkez talimat becerilerini yönetir; içindeki metin Python kodu olarak çalıştırılmaz ve yeni sistem araçları kurmaz. Bulut sohbet sağlayıcısı seçiliyse eşleşen beceri talimatı ilgili istekle birlikte sağlayıcıya gönderilir.


## Sesli CMD komutları

- **🎙 Sürekli Dinle** veya **🔔 Uyandırma** modunu açın. Uyandırma modunda önce “Karaoğlan”, sonra komutunuzu söyleyin.
- “CMD'de kullanıcı adımı göster”, “CMD'de IP ayarlarını göster”, “İndirilenler klasörünü listele” veya “CMD'de şu adrese ping at: example.com” gibi istekler verilebilir.
- Karaoğlan çalıştıracağı komutu onay penceresinde gösterir. **Onayla** seçilmeden komut çalışmaz; mevcut sesli parola seçeneği de kullanılabilir.
- Yalnızca `whoami`, `hostname`, `ipconfig`, `tasklist`, `systeminfo`, kullanıcı klasörleriyle sınırlı `dir` ve dört paketle sınırlı `ping` komutları açıktır. Komut zincirleri, betikler, yönetici komutları ve dosya silme/değiştirme komutları desteklenmez.
- Bu araç Windows'a özgüdür. Komut çıktısı sınırlandırılır ve asistanın yanıtı seçili sohbet sağlayıcısına gönderilebilir.


## Ses gecikmesi ve algılama

- Mikrofon yakalaması kısa bir ses ön belleği tutar; bu, cümlenin ilk hecesinin kesilme olasılığını azaltır. Cümle sonu sessizlik beklemesi 1 saniyeden 0,65 saniyeye indirildi.
- Uyandırma sözcüğü yerel küçük Whisper modeliyle algılanır. “Karaoğlan” dedikten sonra söylenen komut Groq STT ile yazıya çevrilir; bağlantı başarısızsa daha büyük yerel model yedek olur. Uyandırma aşamasındaki ses buluta gönderilmez.
- Groq ses tanıma isteğinin zaman aşımı 15 saniyedir. STT isteğine Türkçe ve uygulamadaki yaygın komut adları için bağlam verilir.
- Normal sohbetlerde araç planlayıcısı çağrılmaz; PC işlemi olabilecek ifadelerde devreye girer. Bu, sıradan konuşmalardaki gereksiz ikinci model çağrısını önler.
- Yanıt sesi önce varsa yerel Türkçe Windows sesiyle başlar. Bu kullanılamazsa Edge TTS denenir; çevrimiçi ses isteği 12 saniyede zaman aşımına uğrar.


## Karakter GIF'leri ekleme

1. Ana pencerede **🎭 Duygu GIF'leri** düğmesine basın.
2. Hancock veya Benyamin'i seçin.
3. Her durumun yanındaki **GIF seç** düğmesine basıp bilgisayarınızdan animasyonlu `.gif` dosyasını seçin.
4. Atamaları değiştirmek veya kaldırmak için aynı ekranı kullanın.

Dosya başına üst sınır 20 MB'tır. GIF'ler yalnızca uygulamanın yerel kullanıcı klasörüne kopyalanır.
