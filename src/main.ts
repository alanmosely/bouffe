import "@fontsource-variable/dm-sans";
import "@fontsource-variable/fraunces";
import "./style.css";
import { mount } from "svelte";
import App from "./App.svelte";
mount(App, { target: document.getElementById("app")! });
