# strony publicznych PDF-ów → wejścia sieci (jak LayoutNet.preprocess); porownaj: różnica wyjść i ramek dwóch wariantów
import sys, glob, os, numpy as np
MEAN = np.array([.485, .456, .406], np.float32); STD = np.array([.229, .224, .225], np.float32)
if sys.argv[1] == 'zrob':
    from PIL import Image
    for i, f in enumerate(sorted(glob.glob(sys.argv[2] + '/*.png'))):
        x = np.asarray(Image.open(f).convert('RGB').resize((608, 800), Image.BILINEAR)).astype(np.float32) / 255
        ((x - MEAN) / STD).transpose(2, 0, 1).astype(np.float32).tofile(f'{sys.argv[3]}/{i:02d}.f32')
else:
    a, b = np.fromfile(sys.argv[2], np.float32), np.fromfile(sys.argv[3], np.float32)
    print(f'{os.path.basename(sys.argv[3])}: największa różnica {np.abs(a - b).max():.2e}, przejść przez próg 0,5: {int(((a > .5) != (b > .5)).sum())} z {a.size}')
