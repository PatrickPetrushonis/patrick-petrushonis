// The Contact form of the home page: where it posts, what it asks and what it says. The Worker
// that receives it accepts firstName, lastName, email, topic and message, with the length limits
// below; a field added here needs the Worker changed to read it.
export interface ContactField {
  name: 'firstName' | 'lastName' | 'email' | 'topic' | 'message';
  label: string;
  type: 'text' | 'email' | 'select' | 'textarea';
  placeholder: string;
  required: boolean;
  // true puts the field beside its neighbor from the large breakpoint up
  half: boolean;
  maxLength: number;
  autocomplete?: string;
  options?: readonly string[];
}

export const CONTACT_ENDPOINT = 'https://api.patrickpetrushonis.com/contact';
export const CONTACT_SUBMIT_LABEL = 'Send Message';
export const CONTACT_SENDING_LABEL = 'Sending…';
export const CONTACT_SUCCESS = 'Thank you for reaching out. Your message is on its way.';
export const CONTACT_ERROR = 'Something went wrong sending your message. Please try again.';

export const CONTACT_FIELDS: readonly ContactField[] = [
  {
    name: 'firstName',
    label: 'First Name',
    type: 'text',
    placeholder: 'Jane',
    required: true,
    half: true,
    maxLength: 100,
    autocomplete: 'given-name',
  },
  {
    name: 'lastName',
    label: 'Last Name',
    type: 'text',
    placeholder: 'Doe',
    required: true,
    half: true,
    maxLength: 100,
    autocomplete: 'family-name',
  },
  {
    name: 'email',
    label: 'Email',
    type: 'email',
    placeholder: 'jane@example.com',
    required: true,
    half: false,
    maxLength: 254,
    autocomplete: 'email',
  },
  {
    name: 'topic',
    label: 'Topic',
    type: 'select',
    placeholder: 'Select a topic',
    required: true,
    half: false,
    maxLength: 200,
    options: ['Game Development', 'Prose Writing', 'Other'],
  },
  {
    name: 'message',
    label: 'Message',
    type: 'textarea',
    placeholder: 'How can I help?',
    required: true,
    half: false,
    maxLength: 5000,
  },
];
