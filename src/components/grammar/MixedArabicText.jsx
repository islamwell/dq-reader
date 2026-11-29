import React from 'react';

const ARABIC_RUN_REGEX =
  /([\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+(?:\s+[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+)*)/g;

const HAS_NON_ARABIC_TEXT_REGEX = /[A-Za-z\u00C0-\u024F\u1E00-\u1EFF0-9]/;

/**
 * Renders mixed English + Arabic text so any Arabic words/letters embedded between
 * English words appear at double size (2em) in the Quran font while keeping
 * continuous RTL cursive shaping and clean line flow.
 */
const MixedArabicText = ({ text }) => {
  if (text == null || text === '') return null;
  const str = String(text);

  if (!HAS_NON_ARABIC_TEXT_REGEX.test(str)) {
    return str;
  }

  const parts = str.split(ARABIC_RUN_REGEX);
  if (parts.length === 1) {
    return str;
  }

  return (
    <>
      {parts.map((part, idx) => {
        if (!part) return null;
        if (idx % 2 === 1) {
          return (
            <bdi
              key={idx}
              dir="rtl"
              data-mixed-arabic="true"
              className="quran-text-pak inline !text-[2em] !leading-[1.3] !tracking-normal normal-case [text-shadow:none] !text-inherit align-middle mx-0.5"
            >
              {part}
            </bdi>
          );
        }
        return <React.Fragment key={idx}>{part}</React.Fragment>;
      })}
    </>
  );
};

export default MixedArabicText;
