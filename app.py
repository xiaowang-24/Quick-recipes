# -*- coding: utf-8 -*-
"""Plant Care Agent v3.2 - 定位功能 + 天气联动(已修复) + AI智能推荐 + 价格模块 + 语音输入"""
import streamlit as st
import os, sys, json, tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from plants_knowledge import (
    PLANTS_DB, recommend_plants, get_plant_by_id, 
    search_plants_online, ai_recommend_plants
)
from weather_service import (
    get_weather, weather_to_tips, get_location_by_ip,
    search_city, get_preset_cities, CITY_PRESETS
)
from plant_analyzer import analyze_plant_image, analyze_plant_by_text, transcribe_audio
from reminders import get_my_plants, add_plant, remove_plant, mark_watered, get_water_reminders


# --- 全局：缓存天气数据（必须在任何页面逻辑之前定义） ---
@st.cache_data(ttl=1800)
def _get_cached_weather(lat, lon):
    return get_weather(lat, lon)


def show_diagnosis(result):
    """统一展示诊断结果"""
    st.success("诊断完成！")
    urgency_color = {"低":"🟢","中":"🟡","高":"🔴"}.get(result.get("urgency",""), "⚪")
    cols = st.columns(2)
    with cols[0]:
        st.markdown(f"**【健康状态】**: {result.get('status','未知')}")
        st.markdown(f"**【可能问题】**: {result.get('problem','未知')}")
        st.markdown(f"**【紧急程度】**: {urgency_color} {result.get('urgency','未知')}")
    with cols[1]:
        st.markdown(f"**【具体表现】**: {result.get('expression','未知')}")
        st.markdown(f"**【养护建议】**: {result.get('advice','未知')}")


def show_plant_card(p, idx="", source="local"):
    """统一展示植物卡片"""
    pr = p.get("price_range", [p.get("price_min", 0), p.get("price_max", 0)])
    pname = p.get("name", f"植物{idx}")
    psname = p.get("scientific_name", "")
    pdiff = p.get("difficulty", 2)
    tag = "AI" if source == "ai" else ("多肉" if pdiff >= 3 else "绿叶")
    off_season_tag = " ⚠️非当季" if p.get("_off_season") else ""
    
    with st.expander(f"{tag} {pname}（{psname}）{off_season_tag}"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**难度**: {'★'*pdiff}")
            st.markdown(f"**光照**: {p.get('light','')}")
            st.markdown(f"**浇水**: {p.get('water','')}")
            st.markdown(f"**温度**: {p.get('temperature','')}")
        with c2:
            pnote = p.get("price_note", "")
            st.markdown(f"**价格**: ¥{pr[0]}-{pr[1]}元 | {pnote}")
            st.markdown(f"**湿度**: {p.get('humidity','')}")
            st.markdown(f"**施肥**: {p.get('fertilizer','')}")
            st.markdown(f"**土壤**: {p.get('soil','')}")
        st.info(f"建议: {p.get('tips','')}")
        st.warning(f"注意: {p.get('warning','')}")
        a1, a2 = st.columns(2)
        with a1:
            pid = p.get("id", f"ai_{idx}")
            if st.button(f"+ 添加到我的植物", key=f"add_{pid}_{source}_{idx}"):
                add_plant(pname, pid)
                st.rerun()
        with a2:
            st.markdown(f"*参考价: ¥{pr[0]}~¥{pr[1]}*")


st.set_page_config(page_title="Plant Care Agent v3.2", page_icon="🌿", layout="wide")
st.title("🌿 Plant Care Agent v3.2")
st.markdown("**智能植物养护推荐系统** — 📍精准定位 · 天气联动 · AI智能推荐")

# --- 侧边栏 ---
st.sidebar.title("功能导航")
st.sidebar.markdown("---")

# ====== 📍 定位功能 ======
with st.sidebar.expander("📍 切换城市", expanded=False):
    st.caption("更改位置以获取当地天气数据")
    
    # 方式1: 从常用城市选择
    preset_cities = get_preset_cities()
    # 当前城市在列表中的索引
    current_city = st.session_state.get("city", "北京")
    default_idx = preset_cities.index(current_city) if current_city in preset_cities else 0
    
    selected_preset = st.selectbox(
        "常用城市", 
        options=preset_cities, 
        index=default_idx,
        key="loc_preset_select",
        help="选择一个常用城市快速定位"
    )
    
    if st.button("✅ 切换到此城市", key="btn_loc_preset", use_container_width=True):
        if selected_preset in get_preset_cities():
            lat, lon = CITY_PRESETS[selected_preset]  # noqa: F821
            st.session_state.lat = lat
            st.session_state.lon = lon
            st.session_state.city = selected_preset
            # 清除缓存让天气重新请求
            _get_cached_weather.clear()  # noqa: F821
            st.rerun()
    
    st.divider()
    
    # 方式2: 搜索任意城市
    search_query = st.text_input("🔍 搜索城市", placeholder="输入城市名，如：杭州、Wuhan...",
        key="loc_search_input")
    
    if search_query and st.button("🔍 搜索", key="btn_loc_search", use_container_width=True):
        with st.spinner("搜索中..."):
            results = search_city(search_query, limit=5)
            st.session_state["_search_results"] = results
    
    # 显示搜索结果
    if st.session_state.get("_search_results"):
        results = st.session_state["_search_results"]
        if isinstance(results, list) and results:
            st.success(f"找到 {len(results)} 个结果：")
            for i, item in enumerate(results):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"**{item['name']}** ({item['lat']:.2f}, {item['lon']:.2f})")
                with col_b:
                    if st.button("选这里", key=f"loc_sel_{i}", use_container_width=True):
                        st.session_state.lat = item["lat"]
                        st.session_state.lon = item["lon"]
                        st.session_state.city = item["name"].split(",")[0].strip()
                        _get_cached_weather.clear()  # noqa: F821
                        st.session_state["_search_results"] = None
                        st.rerun()
        elif isinstance(results, dict) and results.get("error"):
            st.error(results["error"])
    
    # 显示当前位置
    st.divider()
    st.caption(f"📍 当前: **{st.session_state.get('city', '...')}**")
    st.caption(f"坐标: {st.session_state.get('lat', 0):.2f}, {st.session_state.get('lon', 0):.2f}")

st.sidebar.markdown("---")

# ====== API 设置 ======
with st.sidebar.expander("API 设置"):
    api_key = st.text_input("API Key (OpenAI/DeepSeek)", type="password",
        help="支持 OpenAI 或 DeepSeek API Key")
    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key
    ds_base = st.text_input("API Base URL (可选)",
        value=os.environ.get("OPENAI_BASE_URL", ""),
        help="DeepSeek填: https://api.deepseek.com/v1，OpenAI留空")
    if ds_base:
        os.environ["OPENAI_BASE_URL"] = ds_base
    ds_model = st.selectbox("AI模型", 
        ["deepseek-chat", "deepseek-reasoner", "gpt-4o-mini", "gpt-4o"],
        index=0,
        help="选择用于推荐的AI模型")
    os.environ["AI_MODEL"] = ds_model
    if not api_key:
        st.caption("未设置 → 仅本地推荐可用")

page = st.sidebar.radio("选择功能", [
    "首页概览",
    "植物推荐",
    "植物诊断",
    "浇水提醒",
    "植物百科",
])

# 初始化位置
if "lat" not in st.session_state:
    loc = get_location_by_ip()
    st.session_state.lat = loc["lat"]
    st.session_state.lon = loc["lon"]
    st.session_state.city = loc.get("city", "北京")

cached_weather = _get_cached_weather(st.session_state.lat, st.session_state.lon)

# --- 天气联动：初始化 session_state 控件值 ---
if "error" not in cached_weather:
    live_temp = cached_weather.get("temperature", 22)
    live_humi = cached_weather.get("humidity", 50)
else:
    live_temp, live_humi = 22, 50

live_month = datetime.now().month

# 初始化（仅在首次或用户点"使用当前天气"时更新）
for key, default_val in [
    ("rec_month", live_month),
    ("rec_humidity", int(live_humi)),
    ("rec_temp", int(live_temp)),
    ("rec_soil", "通用"),
    ("rec_min_price", 0),
    ("rec_max_price", 200),
    ("ai_month", live_month),
    ("ai_temp", int(live_temp)),
    ("ai_humidity", int(live_humi)),
    ("ai_soil", "通用"),
    ("ai_min_price", 0),
    ("ai_max_price", 200),
]:
    if key not in st.session_state:
        st.session_state[key] = default_val

# 处理"使用当前天气"按钮回调
if st.session_state.get("_use_weather_local"):
    st.session_state.rec_month = live_month
    st.session_state.rec_humidity = int(live_humi)
    st.session_state.rec_temp = int(live_temp)
    st.session_state["_use_weather_local"] = False

if st.session_state.get("_use_weather_ai"):
    st.session_state.ai_month = live_month
    st.session_state.ai_humidity = int(live_humi)
    st.session_state.ai_temp = int(live_temp)
    st.session_state["_use_weather_ai"] = False

# --- 首页 ---
if page == "首页概览":
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("当地天气")
        if "error" not in cached_weather:
            m1, m2 = st.columns(2)
            with m1: st.metric("温度", f"{cached_weather['temperature']}°C")
            with m2: st.metric("湿度", f"{cached_weather['humidity']}%")
            st.caption(f"更新: {cached_weather['updated']} | 位置: {st.session_state.city}")
            tips = weather_to_tips(cached_weather)
            for t in tips: st.info(t)
        else:
            st.warning(f"天气获取失败: {cached_weather.get('error')}")
    with col2:
        st.subheader("待办提醒")
        reminders = get_water_reminders()
        overdue = [r for r in reminders if r["overdue"]]
        upcoming = [r for r in reminders if not r["overdue"]]
        if overdue:
            st.error(f"**{len(overdue)}株植物需要立即浇水！**")
            for r in overdue:
                c1, c2 = st.columns([3, 1])
                with c1: st.write(f"- {r['plant']}（逾期{-r['due_in_days']}天）")
                with c2:
                    if st.button("浇水", key=f"w_{r['plant']}"):
                        pass
        if upcoming:
            st.write(f"**近期计划（{len(upcoming)}株）**")
            for r in upcoming[:5]:
                st.write(f"- {r['plant']}: {r['next_date']}（{r['due_in_days']}天后）")
        if not reminders:
            st.success("暂无提醒，去推荐页添加植物吧！")

    st.subheader("我的植物")
    plants = get_my_plants()
    if plants:
        cols = st.columns(min(3, len(plants)))
        for i, p in enumerate(plants[:6]):
            with cols[i % 3]:
                info = get_plant_by_id(p.get("plant_id", ""))
                price_tag = ""
                if info and "price_range" in info:
                    price_tag = f" | 价格: ¥{info['price_range'][0]}-{info['price_range'][1]}元"
                st.markdown(f"**{p['name']}**{price_tag}")
                st.caption(f"上次浇水: {str(p.get('last_water','未知'))[:10]}")
    else:
        st.info("还没有植物，去「植物推荐」找找吧！")

# --- 植物推荐 ---
elif page == "植物推荐":
    st.subheader("智能植物推荐 v3.2")
    
    # === 实时天气显示栏 ===
    if "error" not in cached_weather:
        w_temp = cached_weather.get("temperature", 22)
        w_humi = cached_weather.get("humidity", 50)
        cur_month = datetime.now().month
        wc1, wc2, wc3, wc4 = st.columns(4)
        with wc1:
            st.metric("📍 位置", st.session_state.city)
        with wc2:
            st.metric("🌡️ 温度", f"{w_temp}°C")
        with wc3:
            st.metric("💧 湿度", f"{w_humi}%")
        with wc4:
            st.metric("📅 月份", f"{cur_month}月")
        st.caption("💡 下方的参数已自动同步当前天气，也可手动调整。点击「使用当前天气」可重置为最新数值。")
    else:
        w_temp, w_humi, cur_month = 22, 50, datetime.now().month
    
    tab_local, tab_ai = st.tabs(["本地推荐", "AI智能推荐"])
    
    # ========== 本地推荐 Tab ==========
    with tab_local:
        with st.container():
            rc1, rc2, rc3, rc4, rc5, rc6 = st.columns(6)
            with rc1:
                month = st.selectbox("月份", list(range(1,13)), 
                    index=st.session_state.rec_month - 1,
                    format_func=lambda x: f"{x}月", key="sel_rec_m")
                st.session_state.rec_month = month
            with rc2:
                humidity = st.slider("环境湿度%", 0, 100, 
                    st.session_state.rec_humidity, key="sl_rec_h")
                st.session_state.rec_humidity = humidity
            with rc3:
                temp_val = st.number_input("温度°C", 
                    value=st.session_state.rec_temp, min_value=-20, max_value=50,
                    key="ni_rec_t")
                st.session_state.rec_temp = temp_val
            with rc4:
                soil = st.selectbox("土壤类型", ["通用","沙质/多肉土","黏土","腐叶土"],
                    index=["通用","沙质/多肉土","黏土","腐叶土"].index(st.session_state.rec_soil) if st.session_state.rec_soil in ["通用","沙质/多肉土","黏土","腐叶土"] else 0,
                    key="sel_rec_s")
                st.session_state.rec_soil = soil
            with rc5:
                min_price = st.number_input("最低价(元)", 
                    value=st.session_state.rec_min_price, min_value=0, max_value=10000,
                    key="ni_rec_min")
                st.session_state.rec_min_price = min_price
            with rc6:
                max_price = st.number_input("最高价(元)", 
                    value=st.session_state.rec_max_price, min_value=0, max_value=10000,
                    key="ni_rec_max")
                st.session_state.rec_max_price = max_price
        
        bc1, bc2 = st.columns([1, 4])
        with bc1:
            if st.button("🌤️ 使用当前天气", key="btn_use_w_local"):
                st.session_state["_use_weather_local"] = True
                st.rerun()
        
        if st.button("推荐植物", type="primary"):
            recs = recommend_plants(month, humidity, soil, min_price, max_price)
            if recs:
                best_count = sum(1 for r in recs if not r.get("_off_season"))
                off_count = len(recs) - best_count
                msg = f"为你推荐 {len(recs)} 种植物"
                if off_count > 0:
                    msg += f"（其中 {best_count} 种当季最佳，{off_count} 种非当季但可养护）"
                st.success(msg)
                for i, p in enumerate(recs):
                    show_plant_card(p, idx=i, source="local")
            else:
                st.warning("当前条件下没有匹配的植物，请调整参数或尝试「AI智能推荐」")
    
    # ========== AI智能推荐 Tab ==========
    with tab_ai:
        st.markdown("**DeepSeek / OpenAI 智能推荐** — 结合实时天气数据，AI 为你精准匹配最适合的植物")
        
        ac1, ac2, ac3, ac4 = st.columns(4)
        with ac1:
            ai_month = st.selectbox("月份", list(range(1,13)),
                index=st.session_state.ai_month - 1,
                format_func=lambda x: f"{x}月", key="sel_ai_m")
            st.session_state.ai_month = ai_month
        with ac2:
            ai_temp = st.number_input("温度°C", 
                value=st.session_state.ai_temp, min_value=-20, max_value=50,
                key="ni_ai_t")
            st.session_state.ai_temp = ai_temp
        with ac3:
            ai_humi = st.slider("湿度%", 0, 100, 
                st.session_state.ai_humidity, key="sl_ai_h")
            st.session_state.ai_humidity = ai_humi
        with ac4:
            ai_soil = st.selectbox("土壤", ["通用","沙质/多肉土","黏土","腐叶土"],
                index=["通用","沙质/多肉土","黏土","腐叶土"].index(st.session_state.ai_soil) if st.session_state.ai_soil in ["通用","沙质/多肉土","黏土","腐叶土"] else 0,
                key="sel_ai_s")
            st.session_state.ai_soil = ai_soil
        
        ap1, ap2 = st.columns(2)
        with ap1:
            ai_min_p = st.number_input("最低价(元)", 
                value=st.session_state.ai_min_price, min_value=0, key="ni_ai_min")
            st.session_state.ai_min_price = ai_min_p
        with ap2:
            ai_max_p = st.number_input("最高价(元)", 
                value=st.session_state.ai_max_price, min_value=0, key="ni_ai_max")
            st.session_state.ai_max_price = ai_max_p
        
        ab1, ab2 = st.columns([1, 4])
        with ab1:
            if st.button("🌤️ 使用当前天气", key="btn_use_w_ai"):
                st.session_state["_use_weather_ai"] = True
                st.rerun()
        
        if st.button("🤖 AI智能推荐", type="primary"):
            if not os.environ.get("OPENAI_API_KEY", ""):
                st.error("请先在左侧边栏设置 API Key（支持 DeepSeek / OpenAI）")
            else:
                model_name = os.environ.get("AI_MODEL", "deepseek-chat")
                with st.spinner(f"正在调用 {model_name} 分析你的环境并推荐..."):
                    result = ai_recommend_plants(
                        month=ai_month, temperature=ai_temp, humidity=ai_humi,
                        soil_type=ai_soil, min_price=ai_min_p, max_price=ai_max_p,
                        count=8, model=model_name
                    )
                    if result.get("error") and not result.get("results"):
                        st.error(f"推荐失败: {result['error']}")
                        st.markdown("""
                        **快速排查：**
                        1. DeepSeek 用户：Base URL 填 `https://api.deepseek.com/v1`
                        2. OpenAI 用户：Base URL 留空
                        3. 确保 API Key 正确且有余额
                        """)
                    elif result.get("results"):
                        used_model = result.get("model", model_name)
                        st.success(f"🤖 {used_model} 推荐 {len(result['results'])} 种植物（基于温度{ai_temp}°C/湿度{ai_humi}%/{ai_month}月）：")
                        for i, p in enumerate(result["results"]):
                            show_plant_card(p, idx=i, source="ai")

# --- 植物诊断 ---
elif page == "植物诊断":
    st.subheader("AI植物诊断")
    tab1, tab2, tab3 = st.tabs(["图片诊断", "文字描述", "语音输入"])

    with tab1:
        img = st.file_uploader("上传植物照片", type=["jpg","jpeg","png","webp"])
        if img and st.button("开始诊断", type="primary"):
            with st.spinner("AI分析中..."):
                tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
                tmp.write(img.read())
                tmp.close()
                result = analyze_plant_image(tmp.name)
                if "error" in result:
                    st.error(result["error"])
                else:
                    show_diagnosis(result)
                os.unlink(tmp.name)

    with tab2:
        text = st.text_area("描述你观察到的植物问题", placeholder="例如：叶片发黄、叶尖枯萎、根部有异味...", height=120)
        if text and st.button("AI分析", key="txt_diag", type="primary"):
            with st.spinner("分析中..."):
                result = analyze_plant_by_text(text)
                if "error" in result:
                    st.error(result["error"])
                else:
                    show_diagnosis(result)

    with tab3:
        st.markdown("**语音输入** — 录制或上传语音，AI自动转文字并诊断植物问题")
        audio_file = st.file_uploader("上传录音文件 (mp3/wav/m4a)", type=["mp3","wav","m4a","ogg","webm"])
        if audio_file:
            st.audio(audio_file)
            if st.button("转文字并诊断", type="primary"):
                if not os.environ.get("OPENAI_API_KEY", ""):
                    st.error("请先设置 API Key（左侧边栏）")
                else:
                    with st.spinner("正在识别语音..."):
                        atmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                        atmp.write(audio_file.read())
                        atmp.close()
                        tr = transcribe_audio(atmp.name)
                        os.unlink(atmp.name)
                        if tr.get("error"):
                            st.error(f"语音识别失败: {tr['error']}")
                        elif not tr.get("text").strip():
                            st.warning("未能识别出文字内容，请确保录音清晰")
                        else:
                            st.success(f"识别结果: **{tr['text']}**")
                            with st.spinner("正在根据语音内容分析..."):
                                result = analyze_plant_by_text(tr["text"])
                                if "error" in result:
                                    st.error(result["error"])
                                else:
                                    show_diagnosis(result)
        st.caption("提示：使用手机录音机录制一段关于植物状况的描述，然后上传即可。支持中文语音。")

elif page == "浇水提醒":
    st.subheader("浇水提醒管理")
    plants = get_my_plants()
    if not plants:
        st.info("还没有添加植物，先去推荐页面添加吧！")
    else:
        with st.expander("+ 快速添加植物"):
            ac1, ac2, ac3 = st.columns(3)
            with ac1:
                new_name = st.text_input("植物名称")
            with ac2:
                new_wd = st.slider("浇水周期(天)", 1, 60, 7)
            with ac3:
                if st.button("添加", key="quick_add"):
                    if new_name:
                        add_plant(new_name, "custom", water_days=new_wd)
                        st.rerun()

        reminders = get_water_reminders()
        for r in reminders:
            col1, col2, col3, col4 = st.columns([4, 2, 1, 1])
            status = "逾期" if r["overdue"] else "正常"
            with col1:
                st.write(f"{status} **{r['plant']}**")
                st.caption(f"上次: {r['last_date']} | 下次: {r['next_date']} | {r['due_in_days']}天")
            with col2:
                if st.button("已浇水", key=f"water_{r['plant']}"):
                    for pp in get_my_plants():
                        if pp["name"] == r["plant"]:
                            mark_watered(pp["id"])
                            break
                    st.rerun()
            with col3:
                if st.button("删除", key=f"del_{r['plant']}"):
                    for pp in get_my_plants():
                        if pp["name"] == r["plant"]:
                            remove_plant(pp["id"])
                            break
                    st.rerun()

# --- 植物百科 ---
elif page == "植物百科":
    st.subheader("植物百科（含价格信息）")
    query = st.text_input("搜索植物", "")
    fc1, fc2 = st.columns(2)
    with fc1:
        f_min = st.number_input("最低价(元)", value=0, key="f_min")
    with fc2:
        f_max = st.number_input("最高价(元)", value=500, key="f_max")

    cols = st.columns(2)
    shown = 0
    for i, p in enumerate(PLANTS_DB):
        if query and query not in p["name"] and query not in p["scientific_name"]:
            continue
        pr = p.get("price_range", [0, 99999])
        if pr[1] < f_min or pr[0] > f_max:
            continue
        with cols[shown % 2]:
            with st.expander(f"{'多肉' if p['difficulty']>=3 else '绿叶'} {p['name']} - ¥{pr[0]}-{pr[1]}元"):
                st.markdown(f"**学名**: {p['scientific_name']}")
                diff_txt = "简单" if p['difficulty']<=1 else ("中等" if p['difficulty']==2 else "较难")
                st.markdown(f"**难度**: {diff_txt} {'★'*p['difficulty']}")
                st.markdown(f"**价格**: {pr[0]}-{pr[1]}元 - {p.get('price_note','')}")
                st.markdown(f"**最佳月份**: {p['best_months']}")
                st.markdown(f"**光照**: {p['light']}")
                st.markdown(f"**浇水**: {p['water']}")
                st.markdown(f"**湿度范围**: {p['min_humidity']}-{p['max_humidity']}%")
                st.info(f"建议: {p['tips']}")
                st.warning(f"注意: {p['warning']}")
        shown += 1
    if shown == 0:
        st.warning("没有找到符合条件的植物，请调整搜索条件")
