from pathlib import Path
import shutil
import re

# Paths
pred_dir = Path(r"C:\Users\rayen\Downloads\road-damage-yolo\runs\detect\predict-4\7for_ detected_already_frames")
labels_dir = Path(r"C:\Users\rayen\Downloads\road-damage-yolo\runs\detect\predict-4\labels")

out_dir = pred_dir / "frames_7for_filtered"
out_dir.mkdir(exist_ok=True)


def extract_frame_number(image_path):
    """Extract frame number from filename (7for_ detected_already_1.jpg -> 1)."""
    match = re.search(r'_(\d+)(?:\.\w+)?$', Path(image_path).stem)
    if match:
        return int(match.group(1))
    return 0


def count_detections(label_path):
    """Count number of detections in YOLO label file."""
    try:
        with open(label_path, 'r') as f:
            lines = f.readlines()
            # Each line is one detection
            return len([line for line in lines if line.strip()])
    except:
        return 0


def is_in_valid_area(center_y, center_x, width, height, road_threshold=0.6, 
                     side_margin=0.1, top_margin=0.15):
    """
    Filter out sky, trees, and image edges:
    - center_y > road_threshold: Keep only lower 40% of image (road area)
    - center_x between side_margin and (1-side_margin): Avoid far left/right edges
    - center_y > top_margin: Avoid top of image (sky/trees)
    """
    in_road_vertically = center_y > road_threshold
    in_image_horizontally = side_margin < center_x < (1 - side_margin)
    not_in_sky = center_y > top_margin
    
    return in_road_vertically and in_image_horizontally and not_in_sky


def extract_bbox_data(label_path):
    """Extract all bounding boxes from YOLO label file."""
    boxes = []
    try:
        with open(label_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line:
                    parts = line.split()
                    if len(parts) >= 5:
                        class_id = int(parts[0])
                        center_x = float(parts[1])
                        center_y = float(parts[2])
                        width = float(parts[3])
                        height = float(parts[4])
                        boxes.append({
                            "class_id": class_id,
                            "center_x": center_x,
                            "center_y": center_y,
                            "width": width,
                            "height": height
                        })
    except:
        pass
    return boxes


def filter_valid_detections(boxes, road_threshold=0.6, side_margin=0.1, top_margin=0.15):
    """
    Filter detections to keep only those in valid areas (road, not sky/trees/edges).
    Return number of valid detections.
    """
    valid_count = 0
    for box in boxes:
        if is_in_valid_area(box["center_y"], box["center_x"], 
                           box["width"], box["height"], 
                           road_threshold, side_margin, top_margin):
            valid_count += 1
    return valid_count


def main():
    print("=" * 70)
    print("SIMPLE FRAME FILTER - Keep frames with ≤3 clean detections")
    print("=" * 70)
    
    # Collect all frames
    print("\n1. Collecting frames...")
    images = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"):
        images.extend(pred_dir.rglob(ext))
    images = sorted(images)
    print(f"   Total frames found: {len(images)}")
    
    # Filter frames
    print("\n2. Filtering frames...")
    frames_to_keep = []
    frames_rejected = {
        "no_detections": 0,
        "too_many": 0,  # >3 detections
        "in_invalid_areas": 0  # In sky/trees/edges
    }
    
    for img_path in images:
        label_path = labels_dir / f"{Path(img_path).stem}.txt"
        
        # Check if label file exists
        if not label_path.exists():
            frames_rejected["no_detections"] += 1
            continue
        
        # Count total detections
        total_detections = count_detections(label_path)
        if total_detections == 0:
            frames_rejected["no_detections"] += 1
            continue
        
        # Extract boxes and count valid ones (in road area, not sky/trees)
        boxes = extract_bbox_data(label_path)
        valid_count = filter_valid_detections(boxes)
        
        # Keep frame only if ≤3 valid detections
        if valid_count > 0 and valid_count <= 3:
            frames_to_keep.append({
                "image_path": img_path,
                "frame_num": extract_frame_number(img_path),
                "total_detections": total_detections,
                "valid_detections": valid_count
            })
        else:
            if valid_count == 0:
                frames_rejected["in_invalid_areas"] += 1
            else:
                frames_rejected["too_many"] += 1
    
    # Copy kept frames
    print("\n3. Copying kept frames...")
    for frame_data in frames_to_keep:
        try:
            shutil.copy2(frame_data["image_path"], out_dir / frame_data["image_path"].name)
        except Exception as e:
            print(f"   Error copying frame {frame_data['frame_num']}: {e}")
    
    # Print results
    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"Output folder: {out_dir}")
    print(f"Total frames kept: {len(frames_to_keep)}")
    print(f"Total frames rejected: {len(images) - len(frames_to_keep)}")
    print(f"  - No detections: {frames_rejected['no_detections']}")
    print(f"  - Too many detections (>3): {frames_rejected['too_many']}")
    print(f"  - Detections only in invalid areas (sky/trees/edges): {frames_rejected['in_invalid_areas']}")
    
    if len(images) > 0:
        print(f"\nKept ratio: {(len(frames_to_keep) / len(images) * 100):.1f}%")
    
    # Show first 10 kept frames
    if frames_to_keep:
        print("\n" + "=" * 70)
        print("SAMPLE OF KEPT FRAMES (First 10)")
        print("=" * 70)
        for i, frame in enumerate(frames_to_keep[:10], 1):
            print(f"{i:2d}. Frame {frame['frame_num']:5d} - "
                  f"Total detections: {frame['total_detections']}, "
                  f"Valid (in road area): {frame['valid_detections']}")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
