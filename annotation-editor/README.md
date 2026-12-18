# Road Annotation Editor

Double-click **Start Editor.cmd** on Windows. Keep its console window open while you work. The editor needs Python 3.10 or later and a browser. It uses a local connection and requires no packages or internet access. You can also run `python annotation-editor/editor.py` from the project folder.

Use **Open folder** to choose a dataset or a folder of JPEGs or PNGs. It recognizes RDD layouts such as `train/images` with `train/annotations/xmls`, Pascal VOC layouts with `JPEGImages` and `Annotations`, and XML files stored alongside the photos.

1. Pick a photo and a classification. With **Draw** active, drag a rectangle around the damage. The number keys **1–5** select the five classes.
2. Click a box on the photo or in the **Boxes** list to select it. Choose a different class to relabel it, check **Difficult / uncertain**, or use **Delete box**. Use **Select** to drag the box or its corner handles. **Undo** reverses changes made since the last save.
3. Use **Save annotations** or go to the next photo to save edits to the source XML. To mark a photo with no visible damage as reviewed, save it with zero boxes. Use the left and right arrow keys to navigate and **Ctrl+S** to save.
4. Use **Export dataset** to make a training copy in a destination of your choice. The export contains unmodified photos under `train/images` and a Pascal VOC file per photo under `train/annotations/xmls`. Photos with no XML get empty annotations, so review those photos before treating them as negative examples.

The boxes are drawn over the original photos in the editor. The JPEGs in the Sarajevo dataset’s `pregled` folder are static previews. The exported training copy uses the originals with separate XML files.

The class names are `D00`, `D10`, `D20`, `D40`, and `sunken manhole`. The first four match RDD2022. The editor displays the former `road hazard` class as `sunken manhole` and uses the new name when saving or exporting. Use `sunken manhole` in your model’s class configuration.
