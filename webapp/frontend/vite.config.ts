import {defineConfig} from 'vite';
export default defineConfig({esbuild:{jsx:'automatic'},server:{host:'127.0.0.1',port:5176,strictPort:true,proxy:{'/api':'http://127.0.0.1:8766'}}});
