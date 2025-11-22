import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { PLYLoader } from 'three/addons/loaders/PLYLoader.js';

class GaussianSplatViewer {
    constructor() {
        this.scene = null;
        this.camera = null;
        this.renderer = null;
        this.controls = null;
        this.currentMesh = null;
        this.autoRotateSpeed = 0;
        this.fps = 0;
        this.lastTime = performance.now();
        this.frameCount = 0;
        this.loader = new PLYLoader();

        this.init();
        this.setupEventListeners();
        this.animate();
    }

    init() {
        const canvas = document.getElementById('canvas');
        const container = canvas.parentElement;

        // Scene
        this.scene = new THREE.Scene();
        this.scene.background = new THREE.Color(0x1a1a1a);

        // Camera
        this.camera = new THREE.PerspectiveCamera(
            75,
            container.clientWidth / container.clientHeight,
            0.1,
            1000
        );
        this.camera.position.set(0, 0, 5);

        // Renderer
        this.renderer = new THREE.WebGLRenderer({
            canvas: canvas,
            antialias: true,
            preserveDrawingBuffer: true  // For screenshots
        });
        this.renderer.setSize(container.clientWidth, container.clientHeight);
        this.renderer.setPixelRatio(window.devicePixelRatio);

        // Controls
        this.controls = new OrbitControls(this.camera, this.renderer.domElement);
        this.controls.enableDamping = true;
        this.controls.dampingFactor = 0.05;
        this.controls.screenSpacePanning = false;
        this.controls.minDistance = 1;
        this.controls.maxDistance = 50;

        // Lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
        this.scene.add(ambientLight);

        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
        directionalLight.position.set(5, 5, 5);
        this.scene.add(directionalLight);

        // Grid helper (optional)
        // const gridHelper = new THREE.GridHelper(10, 10);
        // this.scene.add(gridHelper);
    }

    setupEventListeners() {
        // File input
        document.getElementById('loadFileBtn').addEventListener('click', () => {
            document.getElementById('fileInput').click();
        });

        document.getElementById('fileInput').addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                this.loadModelFromFile(file);
            }
        });

        // Load default chair model
        document.getElementById('loadDefaultBtn').addEventListener('click', () => {
            this.loadModelFromURL('../chair_result.ply', 'chair_result.ply');
        });

        // Drop zone
        const dropZone = document.getElementById('dropZone');

        dropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        });

        dropZone.addEventListener('dragleave', () => {
            dropZone.classList.remove('drag-over');
        });

        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('drag-over');

            const file = e.dataTransfer.files[0];
            if (file && file.name.endsWith('.ply')) {
                this.loadModelFromFile(file);
            } else {
                alert('Please drop a .ply file');
            }
        });

        // Quality selector
        document.getElementById('qualitySelect').addEventListener('change', (e) => {
            this.setQuality(e.target.value);
        });

        // Auto-rotate
        document.getElementById('rotationSpeed').addEventListener('input', (e) => {
            this.autoRotateSpeed = parseFloat(e.target.value);
        });

        // Reset view
        document.getElementById('resetViewBtn').addEventListener('click', () => {
            this.resetView();
        });

        // Screenshot
        document.getElementById('screenshotBtn').addEventListener('click', () => {
            this.takeScreenshot();
        });

        // Handle window resize
        window.addEventListener('resize', () => {
            const container = this.renderer.domElement.parentElement;
            this.camera.aspect = container.clientWidth / container.clientHeight;
            this.camera.updateProjectionMatrix();
            this.renderer.setSize(container.clientWidth, container.clientHeight);
        });
    }

    loadModelFromFile(file) {
        this.showLoading(`Loading ${file.name}...`);

        const reader = new FileReader();
        reader.onload = (e) => {
            const arrayBuffer = e.target.result;
            this.parsePLY(arrayBuffer, file.name);
        };
        reader.onerror = (error) => {
            console.error('Error reading file:', error);
            alert('Error reading file');
            this.hideLoading();
        };
        reader.readAsArrayBuffer(file);
    }

    loadModelFromURL(url, name) {
        this.showLoading(`Loading ${name}...`);

        this.loader.load(
            url,
            (geometry) => {
                this.createMeshFromGeometry(geometry, name);
            },
            (progress) => {
                const percent = (progress.loaded / progress.total) * 100;
                this.showLoading(`Loading ${name}... ${percent.toFixed(0)}%`);
            },
            (error) => {
                console.error('Error loading model:', error);
                alert('Error loading model: ' + error.message);
                this.hideLoading();
            }
        );
    }

    parsePLY(arrayBuffer, name) {
        try {
            const geometry = this.loader.parse(arrayBuffer);
            this.createMeshFromGeometry(geometry, name);
        } catch (error) {
            console.error('Error parsing PLY:', error);
            alert('Error parsing PLY file: ' + error.message);
            this.hideLoading();
        }
    }

    createMeshFromGeometry(geometry, name) {
        // Remove previous mesh
        if (this.currentMesh) {
            this.scene.remove(this.currentMesh);
            this.currentMesh.geometry.dispose();
            this.currentMesh.material.dispose();
        }

        // Center the geometry
        geometry.computeBoundingBox();
        const center = new THREE.Vector3();
        geometry.boundingBox.getCenter(center);
        geometry.translate(-center.x, -center.y, -center.z);

        // Convert spherical harmonic coefficients to RGB colors
        this.convertSHtoRGB(geometry);

        // Create material for Gaussian splats
        // Use point material with vertex colors
        const material = new THREE.PointsMaterial({
            size: 0.03,
            vertexColors: true,
            sizeAttenuation: true,
            transparent: false,
            opacity: 1.0
        });

        // Create points mesh
        this.currentMesh = new THREE.Points(geometry, material);
        this.scene.add(this.currentMesh);

        // Update info
        const vertexCount = geometry.attributes.position.count;
        this.updateModelInfo(name, vertexCount);

        // Auto-fit camera
        this.fitCameraToObject(this.currentMesh);

        this.hideLoading();
    }

    convertSHtoRGB(geometry) {
        // Check if geometry has spherical harmonic coefficients
        const hasSH = geometry.attributes.f_dc_0 &&
                      geometry.attributes.f_dc_1 &&
                      geometry.attributes.f_dc_2;

        const vertexCount = geometry.attributes.position.count;
        const colors = new Float32Array(vertexCount * 3);

        if (hasSH) {
            // Spherical harmonic constant for converting to RGB
            const SH_C0 = 0.28209479177387814;

            const f_dc_0 = geometry.attributes.f_dc_0.array;
            const f_dc_1 = geometry.attributes.f_dc_1.array;
            const f_dc_2 = geometry.attributes.f_dc_2.array;

            for (let i = 0; i < vertexCount; i++) {
                // Convert SH coefficients to RGB
                // Apply SH_C0 constant and sigmoid activation
                let r = 0.5 + SH_C0 * f_dc_0[i];
                let g = 0.5 + SH_C0 * f_dc_1[i];
                let b = 0.5 + SH_C0 * f_dc_2[i];

                // Clamp to [0, 1]
                r = Math.max(0, Math.min(1, r));
                g = Math.max(0, Math.min(1, g));
                b = Math.max(0, Math.min(1, b));

                colors[i * 3] = r;
                colors[i * 3 + 1] = g;
                colors[i * 3 + 2] = b;
            }

            console.log(`Converted ${vertexCount} SH coefficients to RGB colors`);
        } else if (geometry.attributes.color) {
            // Use existing colors
            return;
        } else {
            // Default gray color
            for (let i = 0; i < colors.length; i += 3) {
                colors[i] = 0.8;
                colors[i + 1] = 0.8;
                colors[i + 2] = 0.8;
            }
            console.log(`No color data found, using default gray`);
        }

        geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
    }

    fitCameraToObject(object) {
        const boundingBox = new THREE.Box3();
        boundingBox.setFromObject(object);

        const center = new THREE.Vector3();
        const size = new THREE.Vector3();
        boundingBox.getCenter(center);
        boundingBox.getSize(size);

        const maxDim = Math.max(size.x, size.y, size.z);
        const fov = this.camera.fov * (Math.PI / 180);
        let cameraZ = Math.abs(maxDim / 2 / Math.tan(fov / 2));
        cameraZ *= 1.5; // Add some padding

        this.camera.position.set(center.x, center.y, center.z + cameraZ);
        this.camera.lookAt(center);
        this.controls.target.copy(center);
        this.controls.update();
    }

    setQuality(quality) {
        const qualitySettings = {
            low: { pixelRatio: 0.5, pointSize: 0.015 },
            medium: { pixelRatio: 1.0, pointSize: 0.02 },
            high: { pixelRatio: 1.5, pointSize: 0.025 }
        };

        const settings = qualitySettings[quality];
        this.renderer.setPixelRatio(settings.pixelRatio * window.devicePixelRatio);

        if (this.currentMesh && this.currentMesh.material) {
            this.currentMesh.material.size = settings.pointSize;
        }
    }

    resetView() {
        if (this.currentMesh) {
            this.fitCameraToObject(this.currentMesh);
        } else {
            this.camera.position.set(0, 0, 5);
            this.camera.lookAt(0, 0, 0);
            this.controls.target.set(0, 0, 0);
            this.controls.update();
        }

        this.autoRotateSpeed = 0;
        document.getElementById('rotationSpeed').value = 0;
    }

    takeScreenshot() {
        try {
            this.renderer.render(this.scene, this.camera);
            const dataURL = this.renderer.domElement.toDataURL('image/png');

            const link = document.createElement('a');
            link.download = `gaussian-splat-${Date.now()}.png`;
            link.href = dataURL;
            link.click();

        } catch (error) {
            console.error('Error taking screenshot:', error);
            alert('Error taking screenshot: ' + error.message);
        }
    }

    animate() {
        requestAnimationFrame(() => this.animate());

        // Auto-rotate
        if (this.autoRotateSpeed !== 0) {
            this.controls.autoRotate = true;
            this.controls.autoRotateSpeed = this.autoRotateSpeed * 10;
        } else {
            this.controls.autoRotate = false;
        }

        // Update controls
        this.controls.update();

        // Update FPS counter
        this.frameCount++;
        const currentTime = performance.now();
        if (currentTime >= this.lastTime + 1000) {
            this.fps = Math.round(this.frameCount * 1000 / (currentTime - this.lastTime));
            document.getElementById('fps').textContent = this.fps;
            this.frameCount = 0;
            this.lastTime = currentTime;
        }

        // Render
        this.renderer.render(this.scene, this.camera);
    }

    updateModelInfo(name, vertexCount) {
        document.getElementById('modelName').textContent = name;
        document.getElementById('vertexCount').textContent = vertexCount.toLocaleString();
    }

    showLoading(text) {
        const overlay = document.getElementById('loadingOverlay');
        const loadingText = document.getElementById('loadingText');
        loadingText.textContent = text;
        overlay.classList.remove('hidden');
    }

    hideLoading() {
        const overlay = document.getElementById('loadingOverlay');
        overlay.classList.add('hidden');
    }
}

// Initialize viewer when DOM is ready
window.addEventListener('DOMContentLoaded', () => {
    const viewer = new GaussianSplatViewer();
    console.log('Gaussian Splat Viewer initialized');
});
