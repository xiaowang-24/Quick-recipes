# -*- coding: utf-8 -*-
"""植物知识库 v3 - 本地数据 + AI智能推荐 + 价格筛选 + 天气联动"""
import json, os, re
try:
    from openai import OpenAI
    HAS_GPT = True
except ImportError:
    HAS_GPT = False

PLANTS_DB = [
    {"id":"p001","name":"绿萝","scientific_name":"Epipremnum aureum","difficulty":1,"light":"耐阴，散射光最佳","water":"保持土壤微湿，夏季每周2-3次，冬季每周1次","humidity":"喜欢高湿度（60-80%），可喷雾","temperature":"18-30°C，不低于10°C","soil":"疏松透气，腐叶土+珍珠岩","fertilizer":"生长期每月施稀释液肥1次","season":["spring","summer","autumn"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":40,"max_humidity":95,"tips":"净化空气能力强，适合新装修房间；避免阳光直射","warning":"汁液有毒，放在宠物接触不到的地方","price_range":[5,30],"price_note":"小盆5-15元，大盆/垂吊15-30元"},
    {"id":"p002","name":"吊兰","scientific_name":"Chlorophytum comosum","difficulty":1,"light":"耐阴，也可接受适当光照","water":"土壤干透再浇，夏季每周2次，冬季10天1次","humidity":"适应范围广，50-70%最佳","temperature":"15-25°C","soil":"通用营养土","fertilizer":"春夏季每月施薄肥","season":["spring","summer","autumn"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":30,"max_humidity":80,"tips":"垂挂养护，净化甲醛能力强","warning":"冬季控制浇水，防止烂根","price_range":[5,25],"price_note":"普通品种5-12元，金边/金心品种15-25元"},
    {"id":"p003","name":"多肉植物（拟石莲）","scientific_name":"Echeveria spp.","difficulty":2,"light":"充足阳光，每天4-6小时直射","water":"干透浇透，夏季每10天1次，冬季每月1次","humidity":"低湿度环境，30-50%最佳","temperature":"10-30°C，温差大利于上色","soil":"颗粒土（泥炭+颗粒1:3）","fertilizer":"春秋季每月施多肉专用肥","season":["spring","autumn"],"avoid_months":[6,7,8],"best_months":[1,2,3,4,5,9,10,11,12],"min_humidity":20,"max_humidity":60,"tips":"宁干勿湿，多晒太阳加大温差颜色更美","warning":"夏季高温休眠期严禁浇水，保持通风","price_range":[3,100],"price_note":"普货3-10元，精品/老桩20-100元"},
    {"id":"p004","name":"仙人掌","scientific_name":"Cactaceae","difficulty":1,"light":"强烈阳光，直射越好","water":"极度耐旱，夏季每月1-2次，冬季不浇水","humidity":"极低湿度（10-40%）","temperature":"15-35°C","soil":"沙质颗粒土，排水极好","fertilizer":"生长期（春夏季）每月施薄肥","season":["spring","summer"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":10,"max_humidity":50,"tips":"适合忘性大的人，几个月不管也死不了","warning":"冬季断水，温度不低于5°C","price_range":[5,80],"price_note":"小盆5-15元，金琥/大型品种30-80元"},
    {"id":"p005","name":"龟背竹","scientific_name":"Monstera deliciosa","difficulty":2,"light":"散射光，怕暴晒","water":"土壤表层干了再浇，夏季每周2次","humidity":"喜欢高湿度（60-80%）","temperature":"18-28°C","soil":"疏松透气，腐叶土+泥炭+珍珠岩","fertilizer":"生长期每2周施液肥","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":50,"max_humidity":90,"tips":"叶片大而美，净化甲醛；需立柱攀爬","warning":"叶片有毒性，误食会引起口腔刺激","price_range":[15,200],"price_note":"小苗15-40元，中大盆60-200元"},
    {"id":"p006","name":"虎皮兰","scientific_name":"Sansevieria trifasciata","difficulty":1,"light":"耐阴，散射光或阳光均可","water":"极度耐旱，土壤完全干透再浇，冬季可1个月不浇","humidity":"适应低湿度（30-60%）","temperature":"15-30°C，不低于5°C","soil":"疏松沙质土，排水好","fertilizer":"生长期每月施薄肥或不施肥","season":["spring","summer","autumn"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":20,"max_humidity":70,"tips":"夜间释放氧气，适合卧室；生命力极强","warning":"浇水过多会导致烂根烂叶","price_range":[10,80],"price_note":"短叶虎皮兰10-25元，金边/银脉品种30-80元"},
    {"id":"p007","name":"薄荷","scientific_name":"Mentha haplocalyx","difficulty":2,"light":"充足阳光，每天至少4小时","water":"保持湿润，不能干旱，夏季每天浇","humidity":"喜欢湿润，50-70%","temperature":"15-28°C","soil":"肥沃湿润的园土","fertilizer":"生长期每月施通用肥","season":["spring","summer"],"avoid_months":[11,12,1,2],"best_months":[3,4,5,6,7,8,9],"min_humidity":40,"max_humidity":80,"tips":"可食用，做茶饮调味料；需定期采摘促进分枝","warning":"入侵性强，建议盆栽防止泛滥","price_range":[3,15],"price_note":"普通薄荷3-8元，柠檬薄荷/胡椒薄荷10-15元"},
    {"id":"p008","name":"发财树","scientific_name":"Pachira aquatica","difficulty":3,"light":"明亮散射光，怕暴晒","water":"土壤干透再浇，冬季控水","humidity":"喜欢湿润，50-70%","temperature":"18-28°C，不低于10°C","soil":"疏松透气，腐叶土+园土+沙","fertilizer":"生长期每月施复合肥","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":40,"max_humidity":80,"tips":"寓意好，办公室常见；树干储水能力强","warning":"浇水过多是大忌，极易烂根","price_range":[20,500],"price_note":"小型单杆20-60元，三辫/五辫100-300元，大型300-500元"},
    {"id":"p009","name":"文竹","scientific_name":"Asparagus setaceus","difficulty":3,"light":"散射光，怕阳光直射","water":"保持湿润但不积水，夏季喷雾增湿","humidity":"高湿度（60-80%）","temperature":"15-25°C","soil":"疏松肥沃，腐叶土+泥炭","fertilizer":"生长期每2周施薄肥","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":50,"max_humidity":85,"tips":"株形优雅，适合书房；需经常修剪枯枝","warning":"对烟尘和有毒气体敏感","price_range":[8,50],"price_note":"小盆8-15元，云竹/造型文竹25-50元"},
    {"id":"p010","name":"茉莉花","scientific_name":"Jasminum sambac","difficulty":3,"light":"充足阳光，越晒越香","water":"保持湿润，夏季每天浇","humidity":"喜欢湿润，50-70%","temperature":"22-35°C，不低于5°C","soil":"微酸性肥沃土壤","fertilizer":"花期增施磷钾肥","season":["summer"],"avoid_months":[11,12,1,2,3],"best_months":[4,5,6,7,8,9],"min_humidity":50,"max_humidity":80,"tips":"花香浓郁，可泡茶；需充足阳光才能开花","warning":"不耐寒，北方需入室越冬","price_range":[10,60],"price_note":"普通茉莉10-25元，重瓣/笔尖茉莉30-60元"},
    {"id":"p011","name":"常春藤","scientific_name":"Hedera helix","difficulty":1,"light":"耐阴，散射光","water":"土壤干透浇透，夏季每周1-2次","humidity":"适应广，40-70%","temperature":"10-25°C","soil":"疏松肥沃土壤","fertilizer":"每月施稀薄液肥","season":["spring","summer","autumn"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":35,"max_humidity":75,"tips":"垂吊或攀爬皆宜，净化空气效果好","warning":"果实有毒，避免误食","price_range":[5,30],"price_note":"普通5-15元，花叶常春藤15-30元"},
    {"id":"p012","name":"芦荟","scientific_name":"Aloe vera","difficulty":1,"light":"充足阳光","water":"耐旱，每月1-2次","humidity":"低湿度30-50%","temperature":"15-30°C","soil":"沙质排水好的土壤","fertilizer":"春秋各施一次肥","season":["spring","summer","autumn"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":25,"max_humidity":60,"tips":"叶片凝胶可护肤消炎，实用性强","warning":"冬季控水防冻","price_range":[5,40],"price_note":"库拉索芦荟5-15元，木立芦荟/不夜城15-40元"},
    {"id":"p013","name":"橡皮树","scientific_name":"Ficus elastica","difficulty":2,"light":"明亮散射光","water":"土壤干透再浇，夏季每周1次","humidity":"40-65%","temperature":"18-28°C","soil":"疏松肥沃壤土","fertilizer":"生长期每月一次","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":35,"max_humidity":70,"tips":"叶片厚实有光泽，观叶佳品","warning":"汁液可能引起皮肤过敏","price_range":[15,120],"price_note":"小苗15-40元，黑金刚/花叶品种50-120元"},
    {"id":"p014","name":"一帆风顺（白掌）","scientific_name":"Spathiphyllum wallisii","difficulty":2,"light":"半阴环境，散射光","water":"保持湿润，夏季每周2-3次","humidity":"高湿度60-80%","temperature":"18-28°C","soil":"保水透气的酸性土","fertilizer":"生长期每半月施肥","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":55,"max_humidity":85,"tips":"寓意吉祥，开花时佛焰苞洁白美观","warning":"缺水易萎蔫，及时补水可恢复","price_range":[15,80],"price_note":"小盆15-30元，大盆/多株组合40-80元"},
    {"id":"p015","name":"红掌","scientific_name":"Anthurium andraeanum","difficulty":3,"light":"明亮散射光，忌强光","water":"保持湿润但不可积水","humidity":"高湿度65-85%","temperature":"20-30°C","soil":"疏松透气酸性土","fertilizer":"生长期每半月施复合肥","season":["spring","summer","autumn"],"avoid_months":[12,1],"best_months":[2,3,4,5,6,7,8,9,10,11],"min_humidity":60,"max_humidity":90,"tips":"花期长，花色鲜艳，高档观赏植物","warning":"根系敏感，浇水要适量","price_range":[25,200],"price_note":"小盆25-50元，大盆/精品品种80-200元"},
    # ===== 新增：冬季友好植物 =====
    {"id":"p016","name":"水仙花","scientific_name":"Narcissus tazetta var. chinensis","difficulty":1,"light":"充足阳光","water":"水培换水每3天，土培保持湿润","humidity":"40-70%","temperature":"10-18°C，低温促花","soil":"水培或沙壤土","fertilizer":"无需施肥","season":["winter"],"avoid_months":[5,6,7,8],"best_months":[11,12,1,2,3],"min_humidity":35,"max_humidity":75,"tips":"春节前后开花，香气怡人；水培最简单","warning":"鳞茎有毒，避免误食","price_range":[5,30],"price_note":"种球5-15元，已生根水培15-30元"},
    {"id":"p017","name":"蟹爪兰","scientific_name":"Schlumbergera truncata","difficulty":2,"light":"散射光充足","water":"土壤干了再浇，花期前控水促花","humidity":"50-70%","temperature":"15-25°C，低于10°C休眠","soil":"疏松透气腐叶土","fertilizer":"花蕾期施磷钾肥","season":["winter"],"avoid_months":[6,7,8],"best_months":[10,11,12,1,2,3,4],"min_humidity":45,"max_humidity":75,"tips":"冬春季开花，花色丰富；短日照植物","warning":"花蕾期不要移动位置，否则掉蕾","price_range":[8,60],"price_note":"普通8-20元，嫁接/老桩30-60元"},
    {"id":"p018","name":"长寿花","scientific_name":"Kalanchoe blossfeldiana","difficulty":1,"light":"充足阳光","water":"干透浇透，耐旱","humidity":"30-60%","temperature":"15-28°C","soil":"沙质壤土","fertilizer":"花期前施磷钾肥","season":["winter","spring"],"avoid_months":[7,8],"best_months":[10,11,12,1,2,3,4,5],"min_humidity":25,"max_humidity":65,"tips":"花期超长（数月），花色多样；极好养","warning":"浇水过多易烂根","price_range":[5,40],"price_note":"普通5-15元，重瓣/大花品种20-40元"},
    {"id":"p019","name":"仙客来","scientific_name":"Cyclamen persicum","difficulty":3,"light":"散射光，忌强光直射","water":"保持湿润但不积水，底部浸盆法","humidity":"高湿度60-80%","temperature":"12-20°C，高于25°C休眠","soil":"疏松透气微酸性土","fertilizer":"花期每2周施稀薄液肥","season":["winter"],"avoid_months":[5,6,7,8],"best_months":[10,11,12,1,2,3,4],"min_humidity":55,"max_humidity":85,"tips":"冬春季开花，花型独特像兔耳","warning":"球茎有毒；夏季休眠期需断水放阴凉处","price_range":[10,80],"price_note":"普通10-25元，大花/重瓣品种40-80元"},
    {"id":"p020","name":"一品红","scientific_name":"Euphorbia pulcherrima","difficulty":2,"light":"充足阳光","water":"土壤干了再浇","humidity":"40-65%","temperature":"16-28°C","soil":"疏松透气壤土","fertilizer":"生长期每月施复合肥","season":["winter"],"avoid_months":[5,6,7,8,9],"best_months":[10,11,12,1,2,3,4],"min_humidity":35,"max_humidity":70,"tips":"圣诞季经典花卉，红色苞片喜庆","warning":"乳汁有刺激性，避免接触皮肤和眼睛","price_range":[15,100],"price_note":"小型15-30元，大型/造型50-100元"},
    {"id":"p021","name":"报春花","scientific_name":"Primula malacoides","difficulty":2,"light":"散射光充足","water":"保持湿润，不可干旱","humidity":"高湿度55-80%","temperature":"10-20°C","soil":"肥沃疏松腐叶土","fertilizer":"花期每2周施稀薄液肥","season":["winter","spring"],"avoid_months":[6,7,8],"best_months":[10,11,12,1,2,3,4,5],"min_humidity":50,"max_humidity":85,"tips":"早春开花，花色缤纷；给冬日带来生机","warning":"不耐高温，入夏后逐渐枯萎","price_range":[8,35],"price_note":"普通8-15元，重瓣/大花品种20-35元"},
    {"id":"p022","name":"矾根","scientific_name":"Heuchera spp.","difficulty":1,"light":"半阴到全光照皆可","water":"保持土壤微湿，耐旱","humidity":"30-70%","temperature":"-15至30°C，极耐寒","soil":"排水良好疏松土","fertilizer":"春季施缓释肥","season":["all_year"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":25,"max_humidity":75,"tips":"观叶之王，叶片颜色丰富如彩虹；四季常绿","warning":"夏季高温时需要遮阴","price_range":[8,50],"price_note":"普通8-20元，稀有颜色品种30-50元"},
    {"id":"p023","name":"玉树","scientific_name":"Crassula ovata","difficulty":1,"light":"充足阳光","water":"极度耐旱，每月1-2次","humidity":"低湿度30-50%","temperature":"15-30°C","soil":"沙质颗粒土","fertilizer":"春秋各施一次肥","season":["all_year"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":20,"max_humidity":60,"tips":"肉质茎叶，寿命可达几十年；越养越值钱","warning":"冬季控水防冻","price_range":[5,150],"price_note":"小苗5-20元，老桩/造型50-150元"},
    {"id":"p024","name":"金钱树","scientific_name":"Zamioculcas zamiifolia","difficulty":1,"light":"耐阴，散射光即可","water":"极度耐旱，每月1次甚至更少","humidity":"30-60%","temperature":"18-32°C","soil":"疏松透气沙质土","fertilizer":"生长期每月施薄肥","season":["all_year"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":25,"max_humidity":65,"tips":"寓意招财，办公室首选；极其耐旱耐阴","warning":"浇水过多必烂根，宁干勿湿","price_range":[15,300],"price_note":"小型15-50元，大型/多杆100-300元"},
    {"id":"p025","name":"空气凤梨","scientific_name":"Tillandsia spp.","difficulty":2,"light":"散射光充足","water":"喷雾或浸泡，每周1-2次","humidity":"50-80%","temperature":"10-32°C","soil":"无需土壤！气生植物","fertilizer":"每月喷施稀释液肥","season":["all_year"],"avoid_months":[],"best_months":[1,2,3,4,5,6,7,8,9,10,11,12],"min_humidity":45,"max_humidity":90,"tips":"无需土壤，挂在空中就能活；创意摆件","warning":"需要良好通风，闷湿会腐烂","price_range":[5,80],"price_note":"普通5-15元，稀有品种/组合30-80元"},
]

def get_plant_by_id(pid):
    for p in PLANTS_DB:
        if p["id"] == pid:
            return p
    return None

def get_plants_by_season(month, min_humidity=0, max_humidity=100):
    """按月份+湿度范围筛选，放宽条件"""
    results = []
    for p in PLANTS_DB:
        # 最佳月份直接通过
        if month in p.get("best_months", []):
            if p["min_humidity"] <= max_humidity and p["max_humidity"] >= min_humidity:
                results.append(p)
        # 非最佳月份但不在 avoid_months 中也加入（降低优先级）
        elif month not in p.get("avoid_months", []):
            if p["min_humidity"] <= max_humidity and p["max_humidity"] >= min_humidity:
                p2 = dict(p)
                p2["_off_season"] = True
                results.append(p2)
    return results

def recommend_plants(current_month, humidity, soil_type="通用", min_price=0, max_price=99999):
    """本地推荐 - 放宽过滤条件 + 智能排序"""
    candidates = get_plants_by_season(current_month, 0, 100)
    
    # 土壤类型过滤（宽松）
    if soil_type == "沙质/多肉土":
        candidates = [p for p in candidates if "沙质" in p.get("soil","") or "颗粒" in p.get("soil","") or 
                      p["difficulty"] >= 2 or "仙人掌" in p["name"] or "多肉" in p["name"] or 
                      "芦荟" in p["name"] or "玉树" in p["name"] or "金钱树" in p["name"]]
    elif soil_type == "黏土":
        candidates = [p for p in candidates if p["difficulty"] >= 2]
    elif soil_type == "腐叶土":
        # 腐叶土适合大多数喜湿植物
        pass  # 不严格过滤
    
    # 价格过滤
    candidates = [p for p in candidates if p.get("price_range",[0,99999])[1] >= min_price 
                  and p.get("price_range",[0,0])[0] <= max_price]
    
    # 智能排序：最佳月份 > 非避让月份 > 湿度匹配度 > 难度
    def sort_key(p):
        is_best = 0 if not p.get("_off_season") else 1
        hum_match = abs((p["min_humidity"] + p["max_humidity"]) / 2 - humidity)
        return (is_best, hum_match, p["difficulty"])
    
    candidates.sort(key=sort_key)
    return candidates[:8]

def ai_recommend_plants(month, temperature, humidity, soil_type, min_price=0, max_price=99999, count=8, model="deepseek-chat"):
    """使用 DeepSeek / OpenAI 兼容 API 做智能植物推荐
    
    根据实时天气数据（温度、湿度）+ 用户偏好（月份、土壤、价格）
    调用大模型返回精准推荐结果。
    """
    key = os.environ.get("OPENAI_API_KEY", "")
    base_url = os.environ.get("OPENAI_BASE_URL", "")  # 支持自定义API端点(DeepSeek等)
    
    if not key:
        return {"error": "请先在左侧边栏设置 API Key（支持 OpenAI / DeepSeek 格式）", "results": []}
    
    try:
        # 构建客户端（兼容 DeepSeek）
        client_kwargs = {"api_key": key}
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        
        prompt = f"""你是一个专业的室内园艺顾问。根据以下用户环境信息，推荐{count}种最适合的室内植物。

【用户环境】
- 当前月份：{month}月
- 当前温度：{temperature}°C
- 当前湿度：{humidity}%
- 土壤类型：{soil_type}
- 价格预算：{min_price}-{max_price}元

【要求】
1. 综合考虑季节适应性、温湿度匹配度、养护难度、价格因素
2. 如果当前是冬季（12-2月），优先推荐耐寒/室内过冬植物
3. 如果湿度较低（<40%），优先推荐耐旱植物
4. 如果温度较高（>28°C），注意推荐耐热植物
5. 每种植物包含完整信息

【输出格式】
严格返回JSON数组，每个元素包含：
{{"name":"中文名","scientific_name":"学名","difficulty":1-3数字,"light":"光照需求",
"water":"浇水频率","temperature":"适宜温度","humidity":"适宜湿度","soil":"土壤需求",
"fertilizer":"施肥建议","tips":"养护要点","warning":"注意事项",
"price_min":最低价数字,"price_max":最高价数字,"price_note":"价格说明",
"best_months":[最佳月份列表]}}

只返回JSON数组，不要其他文字。"""

        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2500,
            temperature=0.7,
        )
        text = response.choices[0].message.content.strip()
        
        # 提取JSON（处理可能的markdown代码块包裹）
        json_match = re.search(r'\[[\s\S]*\]', text)
        if json_match:
            results = json.loads(json_match.group())
            # 标记为AI推荐
            for r in results:
                r["_ai_recommended"] = True
            return {"results": results, "model": model}
        else:
            return {"error": f"AI返回格式异常", "raw_text": text[:200], "results": []}
            
    except Exception as e:
        err_msg = str(e)
        if "base_url" in err_msg.lower() or "connection" in err_msg.lower():
            return {"error": f"API连接失败，请检查API地址是否正确。错误: {err_msg}", "results": []}
        return {"error": f"AI推荐失败: {err_msg}", "results": []}

def search_plants_online(query, min_price=0, max_price=99999, count=8):
    """使用AI联网知识搜索更多植物推荐（保留原功能）"""
    key = os.environ.get("OPENAI_API_KEY", "")
    base_url = os.environ.get("OPENAI_BASE_URL", "")
    if not key:
        return {"error": "需要设置 API Key 才能使用联网推荐", "results": []}
    try:
        client_kwargs = {"api_key": key}
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        prompt = f"""你是一个专业的室内园艺顾问。用户想找{query}。
请推荐{count}种适合的室内植物，要求：
1. 每种植物包含：中文名、英文名/学名、养护难度(1-3)、光照需求、浇水频率、适宜温湿度、价格范围(人民币元)、购买建议、养护要点、注意事项
2. 价格区间：{min_price}-{max_price}元
3. 用JSON数组格式返回，每个元素包含字段：name, scientific_name, difficulty(1-3), light, water, temperature, humidity, soil, fertilizer, tips, warning, price_min, price_max, price_note, best_months(列表)
4. 只返回JSON，不要其他文字"""

        response = client.chat.completions.create(
            model=os.environ.get("AI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000
        )
        text = response.choices[0].message.content
        json_match = re.search(r'\[.*\]', text, re.DOTALL)
        if json_match:
            results = json.loads(json_match.group())
            return {"results": results}
        else:
            return {"error": "AI返回格式异常", "raw": text, "results": []}
    except Exception as e:
        return {"error": str(e), "results": []}
