import {
  Sparkles,
  Users,
  Utensils,
  Wallet,
  Brain,
  ShoppingBag,
  ChartColumn,
  UserRound,
  ReceiptText,
  ClipboardCheck,
  History,
  Salad,
  LogIn,
  House,
} from "lucide-react";

export const home = { id: "", title: "Home", icon: House };
export const sections = [
  {
    id: "discover",
    title: "Discover",
    icon: Salad,
    description: "Browse your campus menu.",
  },
  {
    id: "assistant",
    title: "Food assistant",
    icon: Sparkles,
    description: "Tell us your cravings, time and budget.",
  },
  {
    id: "group",
    title: "Group order",
    icon: Users,
    description: "Find a meal everyone can agree on.",
  },
  {
    id: "mess",
    title: "Mess menu",
    icon: Utensils,
    description: "See what’s cooking on campus.",
  },
  {
    id: "budget",
    title: "My budget",
    icon: Wallet,
    description: "Keep your weekly food spend in check.",
  },
  {
    id: "recommendations",
    title: "Food matches",
    icon: Salad,
    description: "Compare suggestions and see how each meal scores.",
  },
  {
    id: "memory",
    title: "Saved dishes",
    icon: Brain,
    description: "Review your tastes and manage what gets remembered.",
  },
  {
    id: "profile",
    title: "My profile",
    icon: UserRound,
    description: "Set your campus and dietary preferences.",
  },
  {
    id: "cart",
    title: "Cart",
    icon: ShoppingBag,
    description: "Review your dishes and final payable amount.",
  },
  {
    id: "checkout",
    title: "Checkout",
    icon: ClipboardCheck,
    description: "Confirm a simulated order without any payment.",
  },
  {
    id: "orders",
    title: "Order history",
    icon: History,
    description: "Look back at your simulated orders.",
  },
  {
    id: "receipt",
    title: "Receipt",
    icon: ReceiptText,
    description: "Check your order breakdown and simulated delivery.",
  },
  {
    id: "analytics",
    title: "Analytics",
    icon: ChartColumn,
    description: "Campus decision trends for analysts.",
  },
  {
    id: "login",
    title: "Account",
    icon: LogIn,
    description: "Access your personal campus profile.",
  },
];
