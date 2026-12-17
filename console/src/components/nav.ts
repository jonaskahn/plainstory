export interface NavItem {
  route: string;
  label: string;
  icon: string;
  /** One plain line saying what the page is for, so nobody has to remember. */
  hint: string;
}

/** The pages. The sidebar and the phone tab bar both read this list. */
export const SECTIONS: { title: string; items: NavItem[] }[] = [
  {
    title: 'Today',
    items: [
      { route: 'home', label: 'Home', icon: 'home', hint: 'What needs you, and where things stand' },
      { route: 'decisions', label: 'Decisions', icon: 'inbox', hint: 'Questions, decisions and change requests' },
    ],
  },
  {
    title: 'Work',
    items: [{ route: 'features', label: 'Features', icon: 'features', hint: 'Every feature, its tasks and tracker items' }],
  },
];

export const NAV: NavItem[] = SECTIONS.flatMap((s) => s.items);
