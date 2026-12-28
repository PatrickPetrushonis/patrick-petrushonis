// The newsletter sign-up page: where the form posts, what it offers and what it says. The Worker
// accepts exactly these values (petrushonis-email-worker, src/subscribe.js) and finds one Resend
// topic per subject and kind, named like "Writing updates"; a choice added here needs the Worker
// and the topics changed.
export interface SubscribeOption {
  value: string;
  label: string;
}

export interface SubscribeGroup {
  name: 'frequency' | 'subjects' | 'kinds';
  legend: string;
  // radio: one value; checkbox: one or more
  type: 'radio' | 'checkbox';
  options: readonly SubscribeOption[];
  // the values checked when the page loads
  checked: readonly string[];
}

export const SUBSCRIBE_ENDPOINT = 'https://api.patrickpetrushonis.com/subscribe';
export const SUBSCRIBE_TITLE = 'Subscribe';
export const SUBSCRIBE_INTRO =
  'Get an email when there is something new. Choose what and how often.';
export const SUBSCRIBE_SUBMIT_LABEL = 'Subscribe';
export const SUBSCRIBE_SENDING_LABEL = 'Sending…';
export const SUBSCRIBE_SUCCESS =
  'Check your email for a link to confirm your subscription. The link works for 24 hours.';
export const SUBSCRIBE_ERROR = 'Something went wrong. Please try again.';
export const SUBSCRIBE_CHOOSE_SUBJECT = 'Choose at least one subject.';
export const SUBSCRIBE_CHOOSE_KIND = 'Choose at least one kind of email.';

// What the page says when the confirmation link sends the visitor back to it: the status in the
// address is one of these keys.
export const SUBSCRIBE_RESULTS = {
  confirmed: 'You are subscribed. Thank you.',
  invalid: 'That link is not valid or has expired. Please sign up again.',
  error: 'Something went wrong confirming your subscription. Please sign up again.',
} as const;

export const SUBSCRIBE_GROUPS: readonly SubscribeGroup[] = [
  {
    name: 'frequency',
    legend: 'How often',
    type: 'radio',
    options: [
      { value: 'weekly', label: 'Weekly' },
      { value: 'monthly', label: 'Monthly' },
    ],
    checked: ['monthly'],
  },
  {
    name: 'subjects',
    legend: 'About',
    type: 'checkbox',
    options: [
      { value: 'writing', label: 'Writing' },
      { value: 'games', label: 'Games' },
    ],
    checked: ['writing', 'games'],
  },
  {
    name: 'kinds',
    legend: 'Which emails',
    type: 'checkbox',
    options: [
      { value: 'updates', label: 'Updates' },
      { value: 'releases', label: 'Releases' },
    ],
    checked: ['updates', 'releases'],
  },
];
