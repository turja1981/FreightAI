"use client";
import { useCallback } from "react";
import { useDropzone } from "react-dropzone";

interface Props {
  onFiles: (files: File[]) => void;
  files: File[];
}

export function UploadZone({ onFiles, files }: Props) {
  const onDrop = useCallback(
    (accepted: File[]) => onFiles(accepted),
    [onFiles],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "video/*": [], "audio/*": [], "image/*": [] },
  });

  return (
    <div className="space-y-3">
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-10 text-center cursor-pointer transition-colors ${
          isDragActive ? "border-blue-500 bg-blue-50" : "border-slate-300 hover:border-slate-400 bg-white"
        }`}
      >
        <input {...getInputProps()} />
        <div className="text-3xl mb-3">📹</div>
        <p className="text-slate-600 font-medium">
          {isDragActive ? "Drop files here..." : "Drag & drop video, audio, or images"}
        </p>
        <p className="text-slate-400 text-sm mt-1">or click to browse · MP4, MOV, JPG, PNG, MP3, WAV</p>
      </div>

      {files.length > 0 && (
        <div className="space-y-1">
          {files.map((f, i) => (
            <div key={i} className="flex items-center gap-2 text-sm text-slate-700 bg-slate-50 px-3 py-2 rounded-lg border">
              <span className="text-slate-400">{f.type.startsWith("video") ? "🎥" : f.type.startsWith("audio") ? "🎵" : "🖼️"}</span>
              <span className="font-medium truncate">{f.name}</span>
              <span className="text-slate-400 ml-auto shrink-0">({(f.size / 1024).toFixed(0)} KB)</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
