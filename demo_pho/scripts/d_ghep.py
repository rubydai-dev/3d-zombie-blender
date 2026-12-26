"""(d) Ghép khung + tiếng -> mp4 bằng Blender: -- <thư mục khung> <file ra>"""
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(R, a[0]); fs = sorted(f for f in os.listdir(D) if f.endswith(".png"))
assert len(fs) == 264, f"moi co {len(fs)}/264 khung"
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; im = bpy.data.images.load(os.path.join(D, fs[0])); s.render.resolution_x, s.render.resolution_y = im.size; s.render.fps = 24; s.frame_start, s.frame_end = 1, 264
s.view_settings.view_transform = "Standard"; q = s.sequence_editor_create(); st = q.strips.new_image("hinh", os.path.join(D, fs[0]), 1, 1); [st.elements.append(f) for f in fs[1:]]; q.strips.new_sound("tieng", os.path.join(R, "out", "tieng.wav"), 2, 1)
r = s.render; r.image_settings.media_type = "VIDEO"; r.image_settings.file_format = "FFMPEG"; r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "HIGH"; r.ffmpeg.audio_codec = "AAC"; r.ffmpeg.audio_bitrate = 192; r.filepath = os.path.join(R, a[1]); bpy.ops.render.render(animation=True)
