"""User-selected character portraits; legacy IDs remain load-compatible only."""
CHARACTERS = (
 ('naruto','Наруто','Naruto','#F4B840'),('kakashi','Какаши','Kakashi','#A4ADCE'),
 ('sasuke','Саске','Sasuke','#7284B5'),('itachi','Итачи','Itachi','#B83D50'),
 ('mikasa','Микаса','Mikasa','#B85A68'),('sakura','Сакура','Sakura','#EDA0B5'),
 ('gojo','Годжо','Gojo','#70C5ED'),('levi','Леви','Levi','#86A28C'),
 ('yuji','Юдзи Итадори','Yuji Itadori','#D88379'),('nobara','Нобара','Nobara','#C3895B'),
 ('eren','Эрен Йегер','Eren Yeager','#8ABBA0'),
 ('l','L','L','#9BA4B5'),('megumi','Мэгуми','Megumi','#7C8DB5'),('light','Лайт Ягами','Light Yagami','#C89770'),
)
ANIME_SKINS=tuple(row[0] for row in CHARACTERS)
GENERIC_SKINS=()
BRANDED_SKINS=()
LEGACY_SKINS=('agent','orbit','seed','ribbon','cat','ghost','moth','nova','fox','panda','owl','otter','moon','jelly','comet','lotus','prism','aurora','claude','grok','openai','gemini','github','mistral','deepseek','ollama')
SKINS=ANIME_SKINS+LEGACY_SKINS
VALID_SKINS=frozenset(SKINS)
def brand_skin(brand):
    return 'gojo'
def skin_rows(language='kk'):
    return [dict(id=i,label=en if language=='en' else local,primary=color,secondary=color,brand=False,brand_id='',kind='anime',image='../ui/characters/chibi/'+i+'.png') for i,local,en,color in CHARACTERS]
