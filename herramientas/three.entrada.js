// Lo que el juego usa de three.js. Para regenerar motor/three.min.js (versión 0.188.0, licencia MIT):
//   npm i three@0.188.0 esbuild && npx esbuild herramientas/three.entrada.js --bundle --minify --format=esm --outfile=motor/three.min.js
export {
  WebGLRenderer, WebGLRenderTarget, Scene, OrthographicCamera, Mesh, SkinnedMesh, Skeleton, Bone, Group, Object3D,
  BufferGeometry, BufferAttribute, InterleavedBuffer, InterleavedBufferAttribute, PlaneGeometry, RingGeometry,
  MeshLambertMaterial, MeshBasicMaterial, MeshDepthMaterial, ShaderMaterial, DirectionalLight, HemisphereLight,
  Color, Vector2, Vector3, Vector4, Matrix3, Matrix4, Box3, Sphere, Quaternion, Euler, CanvasTexture, DataTexture,
  PCFShadowMap, PCFSoftShadowMap, BasicShadowMap, RGBADepthPacking, DoubleSide, FrontSide, BackSide, GreaterDepth, LessEqualDepth,
  AdditiveBlending, NormalBlending, CustomBlending, SrcAlphaFactor, OneMinusSrcAlphaFactor, NoToneMapping, SRGBColorSpace, NoColorSpace, LinearFilter, ClampToEdgeWrapping,
  DynamicDrawUsage, REVISION,
} from 'three';
