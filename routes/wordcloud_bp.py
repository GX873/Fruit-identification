# -*- coding: utf-8 -*-
import io
import base64
from flask import Blueprint, render_template, send_file, request
from flask_login import login_required, current_user
from extensions import db
from models.fruit import Fruit, FruitType

wordcloud_bp = Blueprint('wordcloud_bp', __name__)


def _get_wordcloud_text(type_id=None, origin=None):
    query = Fruit.query

    if type_id:
        query = query.filter(Fruit.type_id == type_id)

    if origin:
        query = query.filter(Fruit.origin == origin)

    fruits = query.all()
    words = []

    for f in fruits:
        if f.name:
            words.append(f.name)

        if f.origin:
            words.append(f.origin)

        if f.type:
            words.append(f.type.name)

    text = " ".join(words)

    if not text.strip():
        text = "水果 苹果 香蕉 梨 菠萝 柑橙"

    return text

@wordcloud_bp.route('/')
@login_required
def index():
    types = FruitType.query.order_by(FruitType.id).all()
    origins = db.session.query(Fruit.origin).filter(
        Fruit.origin.isnot(None), Fruit.origin != ''
    ).distinct().all()
    origins = [o[0] for o in origins]
    return render_template('wordcloud/index.html', types=types, origins=origins)


@wordcloud_bp.route('/api/image')
@login_required
def api_image():
    """生成词云图片并返回（PNG base64 或 直接图片）"""
    type_id = request.args.get('type_id', type=int)
    origin = request.args.get('origin', '').strip() or None
    text = _get_wordcloud_text(type_id=type_id, origin=origin)
    try:
        import wordcloud
        from PIL import Image
        wc = wordcloud.WordCloud(
            font_path=None,
            width=800,
            height=400,
            background_color='white',
            max_words=80,
            colormap='viridis',
        )
        # 中文需要字体，无字体时用英文/数字
        try:
            wc.font_path = 'C:/Windows/Fonts/msyh.ttc'
        except Exception:
            pass
        wc.generate(text)
        img = wc.to_image()
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return send_file(buf, mimetype='image/png')
    except Exception as e:
        # 无 wordcloud 或字体时返回占位
        from PIL import Image
        from PIL import ImageDraw
        from PIL import ImageFont
        img = Image.new('RGB', (800, 400), color=(240, 240, 240))
        d = ImageDraw.Draw(img)
        try:
            d.text((50, 180), '词云图（需安装 wordcloud 与中文字体）', fill=(100, 100, 100))
        except Exception:
            d.text((50, 180), 'Word Cloud', fill=(100, 100, 100))
        buf = io.BytesIO()
        img.save(buf, format='PNG')
        buf.seek(0)
        return send_file(buf, mimetype='image/png')
