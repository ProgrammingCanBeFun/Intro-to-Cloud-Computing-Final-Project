import { useRef, useState } from 'react';
import {
  Alert,
  Button,
  CircularProgress,
  FormControl,
  InputLabel,
  MenuItem,
  Select,
  TextField,
} from '@mui/material';
import AutoFixHighRoundedIcon from '@mui/icons-material/AutoFixHighRounded';
import CloudUploadRoundedIcon from '@mui/icons-material/CloudUploadRounded';
import PaletteRoundedIcon from '@mui/icons-material/PaletteRounded';

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '');

export default function App() {
  const [email, setEmail] = useState('');
  const [file, setFile] = useState(null);
  const [pixelSize, setPixelSize] = useState(12);
  const [palette, setPalette] = useState('classic');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState(false);
  const fileInput = useRef(null);

  function applyFile(selected) {
    setError('');
    setSuccess('');
    if (!selected) {
      setFile(null);
      return true;
    }
    if (!['image/png', 'image/jpeg'].includes(selected.type)) {
      setError('Choose a PNG or JPEG image.');
      setFile(null);
      return false;
    }
    if (selected.size > MAX_FILE_SIZE) {
      setError('Your image must be 10 MiB or smaller.');
      setFile(null);
      return false;
    }
    setFile(selected);
    return true;
  }

  function selectFile(event) {
    if (!applyFile(event.target.files?.[0] ?? null)) {
      event.target.value = '';
    }
  }

  function dropFile(event) {
    event.preventDefault();
    applyFile(event.dataTransfer.files?.[0] ?? null);
  }

  async function generate(event) {
    event.preventDefault();
    setError('');
    setSuccess('');
    if (!API_BASE_URL) {
      setError('The API is not configured. Set VITE_API_BASE_URL and restart the app.');
      return;
    }
    if (!file) {
      setError('Choose a PNG or JPEG image to get started.');
      return;
    }

    setBusy(true);
    try {
      const response = await fetch(`${API_BASE_URL}/upload`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email,
          filename: file.name,
          content_type: file.type,
          file_size: file.size,
          pixel_size: pixelSize,
          palette,
        }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.error || 'Could not start the upload. Please try again.');
      }

      const uploadBody = new FormData();
      Object.entries(payload.upload_fields).forEach(([key, value]) => {
        uploadBody.append(key, value);
      });
      uploadBody.append('file', file);
      const upload = await fetch(payload.upload_url, {
        method: 'POST',
        body: uploadBody,
      });
      if (!upload.ok) {
        throw new Error('Image upload failed. Please try again.');
      }
      setSuccess('Your image is processing. Check your inbox for the download link.');
      setFile(null);
      fileInput.current.value = '';
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : 'Something went wrong.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Pixel Art Studio home">
          <span className="brand-mark"><span /></span>
          <span>tiny<span className="brand-accent">canvas</span></span>
        </a>
        <span className="topbar-note">A little nostalgia, made by you</span>
      </header>

      <section className="hero" aria-labelledby="page-title">
        <div className="eyebrow"><span /> YOUR IMAGE, REIMAGINED</div>
        <h1 id="page-title">Make something<br /><span>pixel perfect.</span></h1>
        <p className="intro">Turn a favorite photo into a pocket-sized piece of pixel art.<br className="desktop-break" /> Pick your style, and we’ll send the finished piece to your inbox.</p>

        <form className="studio-card" onSubmit={generate}>
          <div className="card-heading">
            <div>
              <p className="step-label">THE PIXEL LAB <span>01 — 03</span></p>
              <h2>Start with an image</h2>
            </div>
            <span className="heading-icon"><AutoFixHighRoundedIcon /></span>
          </div>

          <label
            className={`dropzone ${file ? 'has-file' : ''}`}
            htmlFor="image-upload"
            onDragOver={(event) => event.preventDefault()}
            onDrop={dropFile}
          >
            <input
              id="image-upload"
              ref={fileInput}
              type="file"
              accept="image/png,image/jpeg"
              onChange={selectFile}
              aria-label="Choose a PNG or JPEG image"
            />
            <span className="upload-icon"><CloudUploadRoundedIcon /></span>
            <span className="drop-title">{file ? file.name : 'Drop your image here'}</span>
            <span className="drop-caption">{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB · Ready to transform` : 'or click to browse · PNG or JPG · up to 10 MB'}</span>
          </label>

          <TextField
            label="Email address"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
            required
            fullWidth
            autoComplete="email"
            margin="normal"
          />

          <div className="options-row">
            <FormControl fullWidth margin="normal">
              <InputLabel id="pixel-size-label">Pixel size</InputLabel>
              <Select
                labelId="pixel-size-label"
                value={pixelSize}
                label="Pixel size"
                onChange={(event) => setPixelSize(event.target.value)}
              >
                <MenuItem value={8}>Fine · 8 px</MenuItem>
                <MenuItem value={12}>Classic · 12 px</MenuItem>
                <MenuItem value={20}>Chunky · 20 px</MenuItem>
                <MenuItem value={32}>Extra chunky · 32 px</MenuItem>
              </Select>
            </FormControl>
            <FormControl fullWidth margin="normal">
              <InputLabel id="palette-label"><PaletteRoundedIcon className="select-icon" /> Palette</InputLabel>
              <Select
                labelId="palette-label"
                value={palette}
                label="Palette"
                onChange={(event) => setPalette(event.target.value)}
              >
                <MenuItem value="classic">Classic 16</MenuItem>
                <MenuItem value="grayscale">Soft grayscale</MenuItem>
                <MenuItem value="gameboy">Pocket green</MenuItem>
              </Select>
            </FormControl>
          </div>

          {error && <Alert severity="error" className="form-alert">{error}</Alert>}
          {success && <Alert severity="success" className="form-alert">{success}</Alert>}
          <Button
            type="submit"
            variant="contained"
            size="large"
            fullWidth
            disabled={busy}
            endIcon={busy ? <CircularProgress size={18} color="inherit" /> : <AutoFixHighRoundedIcon />}
            className="generate-button"
          >
            {busy ? 'Sending your image…' : 'Generate my pixel art'}
          </Button>
          <p className="privacy-note">Your image stays private. We’ll email you a secure download link.</p>
        </form>

        <div className="steps" aria-label="How it works">
          <div><span>01</span><p>Choose a photo</p></div>
          <i />
          <div><span>02</span><p>Pick your palette</p></div>
          <i />
          <div><span>03</span><p>Check your inbox</p></div>
        </div>
      </section>

      <footer>MADE FOR THE LOVE OF LITTLE THINGS <span>✳</span> TINYCANVAS</footer>
    </main>
  );
}
