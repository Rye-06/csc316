// Vite entry point: loads the global styles and mounts the story page into #app (see index.html).
import { mount } from "svelte";
import "./app.css";
import App from "./App.svelte";
import { forceMotion } from "./lib/utils/inview";

// ?motion in the URL: play animations even under "reduce motion" (the CSS turns them off only without html.motion)
if (forceMotion()) document.documentElement.classList.add("motion");

mount(App, { target: document.getElementById("app")! });
