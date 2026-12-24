import 'dart:io';
import 'package:flutter/material.dart';
import 'package:font_awesome_flutter/font_awesome_flutter.dart';
import 'package:image_picker/image_picker.dart';

/// Lets the technician attach one closing photo. There is no standalone
/// "upload photo" endpoint on the backend — the picked file is held here and
/// sent along with the rest of the closing form by
/// InterventionDetails._submitClose() via POST /work-orders/{id}/close.
class FilesWidget extends StatefulWidget {
  final File? initialFile;
  final ValueChanged<File?> onPhotoSelected;

  const FilesWidget({Key? key, required this.onPhotoSelected, this.initialFile}) : super(key: key);

  @override
  State<FilesWidget> createState() => _FilesWidgetState();
}

class _FilesWidgetState extends State<FilesWidget> {
  File? _image;
  PickedFile? _pickedFile;
  final _picker = ImagePicker();

  @override
  void initState() {
    super.initState();
    _image = widget.initialFile;
  }

  Future<void> _pickImageGallery() async {
    _pickedFile = await _picker.getImage(source: ImageSource.gallery);
    if (_pickedFile != null) {
      setState(() => _image = File(_pickedFile!.path));
      widget.onPhotoSelected(_image);
    }
  }

  Future<void> _pickImageCamera() async {
    _pickedFile = await _picker.getImage(source: ImageSource.camera);
    if (_pickedFile != null) {
      setState(() => _image = File(_pickedFile!.path));
      widget.onPhotoSelected(_image);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      child: Column(
        children: [
          SizedBox(height: 20,),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceEvenly,
            children: [
              OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    side: BorderSide(color: Colors.blue)
                  ),
                  onPressed: _pickImageCamera,
                  icon: FaIcon(FontAwesomeIcons.camera,color: Colors.blue,),
                  label: Text("Prendre une photo", style: TextStyle(color: Colors.blue),)
              ),
              OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                      side: BorderSide(color: Colors.blue)
                  ),
                  onPressed: _pickImageGallery,
                  icon: FaIcon(FontAwesomeIcons.image,color: Colors.blue,),
                  label: Text("Chercher une photo", style: TextStyle(color: Colors.blue),)
              ),
            ],
          ),
          Container(
            alignment: Alignment.center,
            height: MediaQuery.of(context).size.height/3,
            child: _image != null
                ? Image.file(_image!, width: 150, height: 150, fit: BoxFit.cover)
                : const Text('Aucune photo sélectionnée pour cette intervention.'),
          ),
          if (_image != null)
            TextButton.icon(
              onPressed: () {
                setState(() => _image = null);
                widget.onPhotoSelected(null);
              },
              icon: const Icon(Icons.close, color: Colors.red),
              label: const Text('Retirer la photo', style: TextStyle(color: Colors.red)),
            ),
        ],
      ),
    );
  }
}
