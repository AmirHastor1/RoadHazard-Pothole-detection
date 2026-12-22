# Road Annotation Editor

Double-click **Start Editor.cmd** on Windows. Keep its console window open while you work. The editor needs Python 3.10 or later and a browser. It uses a local connection and requires no packages or internet access. You can also run `python annotation-editor/editor.py` from the project folder.

Use **Open folder** to choose a dataset or a folder of JPEGs or PNGs. It recognizes nested dataset layouts such as `train/images` with `train/annotations/xmls`, Pascal VOC layouts with `JPEGImages` and `Annotations`, and XML files stored alongside the photos.

1. Pick a photo. With **Draw** active, drag a rectangle around each pothole. The editor estimates **Small**, **Medium**, **Large**, or **Critical** from the portion of the image covered by the box. Existing boxes without a saved size also get an estimate.
2. Click a box on the photo or in the **Boxes** list to change its size, flag it as **Difficult / uncertain**, or delete it. Choose a class in **Pothole size** to override the estimate, or choose **Automatic** to update the estimate whenever the box changes. **Undo** reverses changes made since the last save.
3. Use **Save annotations** or go to the next photo to save edits to the source XML. Each `D40` object stores its class in `pothole_size` and its size source in `pothole_size_source` (`relative` or `manual`). Save a photo with zero boxes after reviewing it as a negative example. Use the left and right arrow keys to navigate and **Ctrl+S** to save.

The automatic estimate follows the pipeline’s Phase 1 method. It uses fixed cutoffs of about 0.304%, 0.740%, and 1.439% of the photo, calibrated from the 33rd, 66th, and 90th percentiles of the Sarajevo boxes.

Turn on **Car photo perspective** for photos taken looking down the road from a car. It is off by default and saved for each photo. The editor uses the box center in the original photo and tapers the area multiplier from 2× at the top to 1× at the one-third line. The correction updates automatic estimates and preserves the drawn boxes and manual sizes. It is an approximation for camera distance. Review the categories before training.

## Export for fine-tuning

1. Prepare separate training, validation, and test folders. Keep photos from the same drive in the same split. Open each folder in the editor and save the annotations for every photo.
2. Open the training folder and choose **Export dataset** → **YOLO (four size classes)**. Enter the validation and test folder paths, then select a destination. The export includes the original images, normalized YOLO box labels, and a `data.yaml` that points to all three splits. YOLO class IDs are `0 Small`, `1 Medium`, `2 Large`, and `3 Critical`.

For a Pascal VOC copy, select **Pascal VOC XML**. It includes unmodified photos under `train/images` and XML under `train/annotations/xmls`. Both exports require saved XML. Save an empty annotation only after checking that the photo contains no potholes.

The editor draws boxes over the original photos without changing them. The folder export checks for identical files across splits. Keep different views of the same road section together.
