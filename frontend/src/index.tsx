import React from "react";
import { views } from "@apache-superset/core";
import TranslationPanel from "./TranslationPanel";

views.registerView(
  { id: "leena-narang.content-translation.example", name: "Content Translation" },
  "sqllab.panels",
  () => <TranslationPanel />,
);
